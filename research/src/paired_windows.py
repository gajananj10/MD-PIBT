"""Paired-window (lock-step) analysis.

At every planning window, ALL variants plan from the IDENTICAL input state
(positions, priorities, safe paths, window index => identical controlled
tie-breaks). Only the designated --driver's output is committed, so the
trajectory is that of a single algorithm; the other variants are evaluated on
deep copies of the same inputs and their outputs are discarded.

This removes trajectory divergence from the comparison of per-window search
effort: per-window differences are paired on identical inputs.

Per-window record (one CSV row per window and variant): counter deltas, the
call's wall time (perf_counter, call order rotated every window), plan-quality
proxies of the window output (sum of goal distances at window end, agents that
reduce their goal distance, forced waits), whether the output equals the
original's, and any liveness error.
"""
import argparse
import copy
import csv
import gzip
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mdpibt_loader  # noqa: E402
import instrumentation  # noqa: E402
import selective_mdpibt  # noqa: E402
from run_experiment import apply_controlled_tiebreak, _PdbTrap  # noqa: E402

VARIANTS = {
    "orig": None,
    "cache": selective_mdpibt.Config(restore="none", cache=True),
    "restore": selective_mdpibt.Config(restore="cascade", cache=False),
    "combo": selective_mdpibt.Config(restore="cascade", cache=True),
}
KEYS = ["fbp_calls", "candidate_evals", "bump_checks", "restore_checks", "collision_checks_total",
        "candidate_list_builds", "candidate_list_rebuilds", "cache_hits", "candidate_paths_generated",
        "replan_requests", "fallbacks", "clear_subtree_calls", "invalidated_agents", "invalidated_planned",
        "stashed", "preserved_plans", "cleanup_node_ops"]


def make_module(name, seed):
    M = mdpibt_loader.load_original()
    M.pdb = _PdbTrap
    st = instrumentation.Stats()
    apply_controlled_tiebreak(M, st, seed)
    instrumentation.instrument(M, st)
    if VARIANTS[name] is not None:
        instrumentation.set_inner_winPIBTPro(M, selective_mdpibt.make_winPIBTPro(M, VARIANTS[name], st))
    return M, st


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--driver", default="orig", choices=list(VARIANTS))
    p.add_argument("--mapFile", required=True); p.add_argument("--scenFile", required=True)
    p.add_argument("--agentNum", type=int, required=True); p.add_argument("--maxSteps", default="2x")
    p.add_argument("--seed", type=int, default=0); p.add_argument("--timeLimit", type=int, default=600)
    p.add_argument("--window_size", type=int, default=3); p.add_argument("--max_replans", type=int, default=100)
    p.add_argument("--commit_steps", type=int, default=1); p.add_argument("--max_bump_agents", type=int, default=1)
    p.add_argument("--find_path_strat", default="EPIBT"); p.add_argument("--parent_selection_strat", default="10")
    p.add_argument("--allow_replan_l2h", type=lambda x: str(x).lower() == "true", default=True)
    p.add_argument("--outWindowsCSV", required=True); p.add_argument("--outSummaryJSONL", required=True)
    p.add_argument("--outputPathsFile", required=True); p.add_argument("--tag", default="")
    p.add_argument("--workdir", default=os.path.join(HERE, "..", "work"))
    args = p.parse_args(argv)
    for k in ("mapFile", "scenFile", "outWindowsCSV", "outSummaryJSONL", "outputPathsFile"):
        setattr(args, k, os.path.abspath(getattr(args, k)))
    args.outputCSVFile = os.path.join(os.path.dirname(args.outWindowsCSV), "upstream_rows_paired.csv")
    os.makedirs(args.workdir, exist_ok=True); os.chdir(args.workdir)

    mods = {v: make_module(v, args.seed) for v in VARIANTS}
    names = list(VARIANTS)
    D, Dst = mods[args.driver]
    goal = {}
    rows = []
    win = [0]

    def quality(res, cur_locs, dists):
        paths, forced = res
        h_end = h_prog = 0
        for a, pth in paths.items():
            h0 = dists[a][cur_locs[a][0], cur_locs[a][1]]
            h1 = dists[a][pth[-1][0], pth[-1][1]]
            h_end += int(h1); h_prog += int(h1 < h0)
        return h_end, h_prog, len(forced)

    real_inner = {v: mods[v][0].winPIBTPro for v in names}  # instrumented wrappers

    def lockstep(grid_map, distances, current_positions, goal_locations, agent_priorities,
                 window_size, max_replans, safe_paths, **kw):
        w = win[0]; win[0] += 1
        order = names[w % len(names):] + names[:w % len(names)]  # rotate call order
        results = {}
        # copies are taken BEFORE any planner runs: the driver mutates safe_paths in place
        copies = {v: copy.deepcopy(safe_paths) for v in names if v != args.driver}
        for v in order:
            M, st = mods[v]
            before = {k: st.c[k] for k in KEYS}
            sp = safe_paths if v == args.driver else copies[v]
            t0 = time.perf_counter(); err = None
            try:
                out = real_inner[v](grid_map, distances, current_positions.copy(), goal_locations,
                                    agent_priorities.copy(), window_size, max_replans, sp, **kw)
            except Exception as e:
                if v == args.driver:
                    raise
                out, err = None, f"{type(e).__name__}: {e}"
                st.window_idx = Dst.window_idx  # keep tie-break window index aligned
            dt = time.perf_counter() - t0
            row = {"window": w, "variant": v, "t_window": dt, "error": err}
            row.update({k: st.c[k] - before[k] for k in KEYS})
            if out is not None:
                row["h_end"], row["n_progress"], row["n_forced"] = quality(out, current_positions, distances)
                results[v] = {a: list(map(tuple, pth)) for a, pth in out[0].items()}
                ret = out if v == args.driver else None
                if ret is not None:
                    driver_out = ret
            rows.append(row)
        for r in rows[-len(names):]:
            r["same_plan_as_orig"] = (r["variant"] in results and "orig" in results
                                      and results[r["variant"]] == results["orig"])
        return driver_out

    # the driver module's simulate() calls ITS OWN M.winPIBTPro -> replace with lock-step
    D.winPIBTPro = lockstep
    t0 = time.perf_counter(); error = None
    try:
        D.main(argparse.Namespace(**{**vars(args), "outputPathsFile": args.outputPathsFile}))
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
    res = getattr(Dst, "result", None)
    os.makedirs(os.path.dirname(args.outWindowsCSV), exist_ok=True)
    with gzip.open(args.outWindowsCSV, "wt", newline="") as f:
        cols = ["window", "variant", "t_window", "error", "same_plan_as_orig", "h_end", "n_progress", "n_forced"] + KEYS
        wtr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); wtr.writeheader(); wtr.writerows(rows)
    summ = {"tag": args.tag, "driver": args.driver, "map": os.path.basename(args.mapFile),
            "scen": os.path.basename(args.scenFile), "agentNum": args.agentNum, "seed": args.seed,
            "max_bump_agents": args.max_bump_agents, "windows": win[0], "error": error,
            "wall": time.perf_counter() - t0}
    if res is not None:
        summ.update(success=bool(res[4]), flowtime=int(res[1]), makespan=int(res[2]), agents_at_goal=int(res[3]))
    with open(args.outSummaryJSONL, "a") as f:
        f.write(json.dumps(summ) + "\n")


if __name__ == "__main__":
    main()

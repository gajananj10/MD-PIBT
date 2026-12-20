"""Stage 9 driver: one run of the UNMODIFIED upstream MD-PIBT (small or large agents) with
exactly one diagnostic investigation attached (or none, for the verification baseline).

  --solver small   oneshot/MD-PIBT/MDPIBT.py                    (sha256 checked)
  --solver large   oneshot/MDPIBT_bigagents/multi_size_MDPIBT.py (sha256 checked)
  --investigation none | waste | parent

Every mode applies the same two things as the Stage 7 study (run_experiment.py):
  * controlled tie-break: candidate-list tie-breaks from random.Random("seed|window|start|goal");
  * pdb.set_trace() in upstream is replaced by an exception (recorded, never hidden).
'none' therefore defines the reference behaviour; waste/parent runs must produce byte-identical
solutions (verified by sha256 of the paths file, see scripts/stage9_*.sh).
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import os
import random as _random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import diag_hooks  # noqa: E402

SOLVERS = {
    "small": (os.path.join(REPO, "oneshot", "MD-PIBT", "MDPIBT.py"),
              "b6087b1c679baffeb760c2b198293d4ba561a2ed3ad70b9487a577922eb1a11e"),
    "large": (os.path.join(REPO, "oneshot", "MDPIBT_bigagents", "multi_size_MDPIBT.py"),
              "21fbe1f56a6dd38bc98477c771a2f3b2ed62af342a0164db879f4ab5df049c44"),
}
_n = itertools.count()


def load(solver):
    path, sha = SOLVERS[solver]
    with open(path, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    if h != sha:
        raise RuntimeError(f"upstream {path} changed: {h} != {sha}")
    spec = importlib.util.spec_from_file_location(f"diag_{solver}_{next(_n)}", path)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    return M


class _PdbTrap:
    @staticmethod
    def set_trace():
        raise RuntimeError("upstream reached pdb.set_trace() (state the upstream code considers unreachable)")


def prepare(args):
    M = load(args.solver)
    M.pdb = _PdbTrap
    state = {"window": -1}
    # controlled tie-break (identical to run_experiment.apply_controlled_tiebreak)
    orig_enum = M.enumerate_all_paths_window
    real_random = M.random

    def enumerate_all_paths_window(grid_map, start, goal, distances, window_size, max_paths=625):
        M.random = _random.Random(f"{args.seed}|{state['window']}|{tuple(map(int, start))}|{tuple(map(int, goal))}")
        try:
            return orig_enum(grid_map, start, goal, distances, window_size, max_paths)
        finally:
            M.random = real_random
    M.enumerate_all_paths_window = enumerate_all_paths_window
    large = args.solver == "large"
    diag = None
    if args.investigation == "waste":
        diag = diag_hooks.WasteDiag(M, large, args.eventsOut)
    elif args.investigation == "parent":
        diag = diag_hooks.ParentDiag(M, large, args.eventsOut, strat=args.parent_selection_strat)
    # outermost: window counter for the tie-break key
    inner = M.winPIBTPro

    def winPIBTPro(*a, **k):
        state["window"] += 1
        return inner(*a, **k)
    M.winPIBTPro = winPIBTPro
    orig_sim = M.simulate

    def simulate(*a, **k):
        r = orig_sim(*a, **k)
        state["result"] = r
        return r
    M.simulate = simulate
    return M, diag, state


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--solver", choices=["small", "large"], required=True)
    p.add_argument("--investigation", choices=["none", "waste", "parent"], required=True)
    p.add_argument("--tag", default="")
    p.add_argument("--metricsJSONL", required=True)
    p.add_argument("--eventsOut", default=None, help="gzip JSONL of raw events")
    p.add_argument("--mapFile", required=True)
    p.add_argument("--scenFile", required=True)
    p.add_argument("--agentNum", type=int, required=True)
    p.add_argument("--maxSteps", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--timeLimit", type=int, default=60000)
    p.add_argument("--outputCSVFile", required=True)
    p.add_argument("--outputPathsFile", default="paths.npy")
    p.add_argument("--window_size", type=int, default=3)
    p.add_argument("--max_replans", type=int, default=100)
    p.add_argument("--commit_steps", type=int, default=1)
    p.add_argument("--max_bump_agents", type=int, default=1)
    p.add_argument("--find_path_strat", default="EPIBT", choices=["EPIBT", "PIBT"])
    p.add_argument("--allow_replan_l2h", type=lambda x: str(x).lower() == "true", default=True)
    p.add_argument("--parent_selection_strat", default="10")
    p.add_argument("--workdir", required=True)
    args = p.parse_args(argv)
    for k in ("mapFile", "scenFile", "outputCSVFile", "outputPathsFile", "metricsJSONL", "eventsOut"):
        if getattr(args, k):
            setattr(args, k, os.path.abspath(getattr(args, k)))
    os.makedirs(args.workdir, exist_ok=True)
    os.chdir(args.workdir)  # upstream writes heuristics/ relative to cwd

    M, diag, state = prepare(args)
    t0 = time.perf_counter()
    error = None
    try:
        M.main(args)
    except Exception as e:  # recorded, never hidden
        error = f"{type(e).__name__}: {e}"
    if diag is not None:
        if isinstance(diag, diag_hooks.ParentDiag):
            diag._flush()
        diag.close()
    out = {"tag": args.tag, "solver": args.solver, "investigation": args.investigation,
           "map": os.path.basename(args.mapFile), "scen": os.path.basename(args.scenFile),
           "agentNum": args.agentNum, "seed": args.seed, "maxSteps": args.maxSteps,
           "window_size": args.window_size, "max_replans": args.max_replans,
           "max_bump_agents": args.max_bump_agents, "find_path_strat": args.find_path_strat,
           "parent_selection_strat": args.parent_selection_strat, "tiebreak": "controlled",
           "error": error, "wall": round(time.perf_counter() - t0, 3), "windows": state["window"] + 1}
    res = state.get("result")
    if res is not None:
        out.update(success=bool(res[4]), flowtime=int(res[1]), makespan=int(res[2]), agents_at_goal=int(res[3]))
    if diag is not None:
        out.update(dict(diag.c))
        if isinstance(diag, diag_hooks.WasteDiag):
            out.update(t_enum_inner=round(diag.t_enum, 4), t_fbp_inner=round(diag.t_fbp, 4))
    with open(args.metricsJSONL, "a") as f:
        f.write(json.dumps(out) + "\n")
    return 0 if error is None else 2


if __name__ == "__main__":
    sys.exit(main())

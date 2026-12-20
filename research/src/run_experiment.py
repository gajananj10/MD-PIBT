"""Single-run driver for original / instrumented / selective MD-PIBT.

It loads a fresh copy of the unmodified upstream module, applies in-memory
instrumentation, optionally swaps the window planner for the selective variant,
optionally replaces the candidate tie-break RNG with a controlled one, and then
calls the upstream main() unchanged (same parsing, seeding, simulation loop,
CSV row and .npy output).  Extra metrics are written to --metricsJSONL.

Algorithms (--algo):
  original     upstream winPIBTPro (instrumented, behaviour unchanged)
  selective    research winPIBTPro (selective_mdpibt.py) with --restore/--cache

Tie-break (--tiebreak):
  global       upstream behaviour: random.random() from the global stream
  controlled   tie-breaks drawn from random.Random("seed|window|start|goal"), so that
               re-enumerating the same agent in the same window yields the identical
               list and A/B runs differ only through algorithmic decisions.
               Applied identically to every algorithm.
"""
import argparse
import json
import os
import random as _random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mdpibt_loader  # noqa: E402
import instrumentation  # noqa: E402


def apply_controlled_tiebreak(M, stats, seed):
    orig_enum = M.enumerate_all_paths_window
    real_random = M.random

    def enumerate_all_paths_window(grid_map, start, goal, distances, window_size, max_paths=625):
        rng = _random.Random(f"{seed}|{stats.window_idx}|{tuple(map(int, start))}|{tuple(map(int, goal))}")
        M.random = rng  # enumerate_all_paths_window only uses random.random()
        try:
            return orig_enum(grid_map, start, goal, distances, window_size, max_paths)
        finally:
            M.random = real_random

    M.enumerate_all_paths_window = enumerate_all_paths_window


class _PdbTrap:
    @staticmethod
    def set_trace():
        raise RuntimeError("upstream reached pdb.set_trace() (state the upstream code considers unreachable)")


def build(args):
    mdpibt_loader.assert_original_untouched()
    M = mdpibt_loader.load_original()
    M.pdb = _PdbTrap  # the upstream would open an interactive debugger here
    stats = instrumentation.Stats()
    if args.tiebreak == "controlled":
        apply_controlled_tiebreak(M, stats, args.seed)
    if args.no_instrument:
        # Timing mode: no counters on upstream functions. Only a window counter (needed by the
        # controlled tie-break) wraps winPIBTPro, identically for every algorithm.
        inner = M.winPIBTPro
        if args.algo == "selective":
            import selective_mdpibt
            inner = selective_mdpibt.make_winPIBTPro(
                M, selective_mdpibt.Config(restore=args.restore, cache=args.cache), stats)

        def winPIBTPro(*a, **k):
            stats.window_idx += 1
            return inner(*a, **k)
        M.winPIBTPro = winPIBTPro
        orig_sim = M.simulate

        def simulate(*a, **k):
            t0, c0 = time.perf_counter(), time.process_time()
            r = orig_sim(*a, **k)
            stats.t["t_simulate"] += time.perf_counter() - t0
            stats.t["cpu_simulate"] += time.process_time() - c0
            stats.result = r
            return r
        M.simulate = simulate
        return M, stats
    instrumentation.instrument(M, stats)
    if args.algo == "selective":
        import selective_mdpibt
        cfg = selective_mdpibt.Config(restore=args.restore, cache=args.cache)
        instrumentation.set_inner_winPIBTPro(M, selective_mdpibt.make_winPIBTPro(M, cfg, stats))
    elif args.algo != "original":
        raise ValueError(args.algo)
    return M, stats


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--algo", default="original", choices=["original", "selective"])
    p.add_argument("--restore", default="rooted", choices=["none", "rooted", "cascade", "independent"])
    p.add_argument("--cache", type=lambda x: str(x).lower() == "true", default=False)
    p.add_argument("--tiebreak", default="global", choices=["global", "controlled"])
    p.add_argument("--tag", default="")
    p.add_argument("--no-instrument", dest="no_instrument", action="store_true",
                   help="timing mode: no counters (only upstream CSV runtime + process CPU time)")
    p.add_argument("--metricsJSONL", required=True)
    # upstream arguments (same names / defaults as MDPIBT.py)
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
    p.add_argument("--workdir", default=os.path.join(HERE, "..", "work"))
    args = p.parse_args(argv)
    for k in ("mapFile", "scenFile", "outputCSVFile", "outputPathsFile", "metricsJSONL"):
        setattr(args, k, os.path.abspath(getattr(args, k)))
    os.makedirs(args.workdir, exist_ok=True)
    os.chdir(args.workdir)  # upstream writes heuristics/ relative to cwd

    M, stats = build(args)
    t0 = time.perf_counter()
    c0 = time.process_time()
    error = None
    try:
        M.main(args)
    except Exception as e:  # recorded, never hidden
        error = f"{type(e).__name__}: {e}"
    wall = time.perf_counter() - t0
    cpu = time.process_time() - c0
    res = getattr(stats, "result", None)
    out = {
        "tag": args.tag, "algo": args.algo, "restore": args.restore if args.algo == "selective" else "n/a",
        "cache": args.cache if args.algo == "selective" else False, "tiebreak": args.tiebreak,
        "map": os.path.basename(args.mapFile), "scen": os.path.basename(args.scenFile),
        "agentNum": args.agentNum, "seed": args.seed, "maxSteps": args.maxSteps,
        "window_size": args.window_size, "max_replans": args.max_replans,
        "max_bump_agents": args.max_bump_agents, "find_path_strat": args.find_path_strat,
        "parent_selection_strat": args.parent_selection_strat,
        "error": error, "wall_main": round(wall, 6), "cpu_main": round(cpu, 6),
        "instrumented": not args.no_instrument,
    }
    if res is not None:
        _, cost, makespan, at_goal, success, mfw, mfwp = res
        out.update(success=bool(success), flowtime=int(cost), makespan=int(makespan),
                   agents_at_goal=int(at_goal), max_active_forced_wait=int(mfw),
                   max_active_forced_wait_prop=float(mfwp))
    out.update(stats.as_dict())
    with open(args.metricsJSONL, "a") as f:
        f.write(json.dumps(out) + "\n")
    return 0 if error is None else 2


if __name__ == "__main__":
    sys.exit(main())

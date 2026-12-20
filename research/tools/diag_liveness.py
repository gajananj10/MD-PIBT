"""Liveness diagnosis (formal doc §6). usage: POL=cascade|rooted python tools/diag_liveness.py map:scen:N ...
Runs the selective planner (seed 0, max_bump_agents=1000, controlled tie-break, step cap 2000) and prints
restoration diagnostics and, on a parentless failure, the failing agent's state."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "src"))
from types import SimpleNamespace
import numpy as np, run_experiment as R
maps = os.path.join(HERE, "..", "..", "oneshot", "maps", "small")
for tag in sys.argv[1:]:
    m, s, n = tag.split(":")
    a = SimpleNamespace(algo="selective", restore=os.environ.get("POL", "rooted"), cache=False, tiebreak="controlled",
                        seed=0, no_instrument=False)
    M, st = R.build(a)
    M.tqdm = lambda total=None: SimpleNamespace(update=lambda *x: None, close=lambda: None)
    g = M.parse_map_file(f"{maps}/maps/{m}.map"); S, G = M.parse_scene(f"{maps}/mapf-scen-random/{m}-random-{s}.scen")
    S, G = S[:int(n)], G[:int(n)]; d = [M.compute_distances_bfs(g, tuple(x)) for x in G]
    np.random.seed(0); M.random.seed(0)
    args = SimpleNamespace(window_size=3, max_replans=100, commit_steps=1, max_bump_agents=1000, find_path_strat="EPIBT",
                           allow_replan_l2h=True, parent_selection_strat="10", timeLimit=0)
    try:
        M.simulate(g, d, S, G, 2000, args); err = None
    except Exception as e:
        err = str(e)[:40]
    c = st.c
    print(tag, "error:", err, "| restored:", c["preserved_plans"], "in_queue:", c["restored_in_queue"],
          "not_in_queue:", c["restored_not_in_queue"], "without_hard_parent:", c["restored_without_hard_parent"],
          "| failure:", getattr(st, "parentless_failure", None))

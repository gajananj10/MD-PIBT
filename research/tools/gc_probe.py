"""Serial GC probe (study report §6). usage: python tools/gc_probe.py map:scen:N B gcon|gcoff orig|selnone|cache|restore"""
import gc, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "src"))
from types import SimpleNamespace
import numpy as np, run_experiment as R
cfg, B, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
m, s, n = cfg.split(":")
algo, restore, cache = {"orig": ("original", "none", False), "cache": ("selective", "none", True),
                        "restore": ("selective", "rooted", False), "selnone": ("selective", "none", False)}[sys.argv[4]]
M, st = R.build(SimpleNamespace(algo=algo, restore=restore, cache=cache, tiebreak="controlled", seed=0, no_instrument=True))
M.tqdm = lambda total=None: SimpleNamespace(update=lambda *x: None, close=lambda: None)
mp = os.path.join(HERE, "..", "..", "oneshot", "maps", "small")
g = M.parse_map_file(f"{mp}/maps/{m}.map"); S, G = M.parse_scene(f"{mp}/mapf-scen-random/{m}-random-{s}.scen")
S, G = S[:int(n)], G[:int(n)]; d = [M.compute_distances_bfs(g, tuple(x)) for x in G]
vd = [x[a[0], a[1]] for x, a in zip(d, S) if x[a[0], a[1]] != -1]
np.random.seed(0); M.random.seed(0)
args = SimpleNamespace(window_size=3, max_replans=100, commit_steps=1, max_bump_agents=B, find_path_strat="EPIBT",
                       allow_replan_l2h=True, parent_selection_strat="10", timeLimit=0)
gct = [0.0, 0, 0]
def cb(phase, info, t=[0]):
    if phase == "start": t[0] = time.perf_counter()
    else: gct[0] += time.perf_counter() - t[0]; gct[1] += 1; gct[2] += info["collected"]
if mode == "gcoff": gc.disable()
gc.callbacks.append(cb)
t0 = time.perf_counter(); r = M.simulate(g, d, S, G, 2 * max(vd), args); t = time.perf_counter() - t0
print(json.dumps({"cfg": cfg, "B": B, "variant": sys.argv[4], "gc": mode, "t_simulate": round(t, 3),
                  "gc_time": round(gct[0], 3), "gc_collections": gct[1], "flowtime": int(r[1])}))

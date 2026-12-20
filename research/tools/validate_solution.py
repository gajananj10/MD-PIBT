"""Independent validator for one-shot MAPF solutions saved as (T, N, 2) .npy arrays.

Written separately from the solver code (does not import MDPIBT.py) so that
validity is not checked by the same code that produced the solution.

Checks:
  1. shape is (T, N, 2) with T >= 1
  2. row 0 equals the scenario start locations (row, col)
  3. every occupied cell is in-bounds and traversable on the map
  4. every transition is a wait or a 4-neighbour unit move
  5. no vertex conflict: two agents in the same cell at the same timestep
  6. no edge (swap) conflict: a_i: u->v and a_j: v->u at the same step
  7. (reported, not a validity criterion) whether every agent ends at its goal
"""
import argparse
import json
import sys

import numpy as np

BLOCKED = set("@OTW")


def load_map(path):
    with open(path) as f:
        lines = [l.rstrip("\n") for l in f]
    idx = next(i for i, l in enumerate(lines) if l.strip() == "map")
    rows = [l.strip() for l in lines[idx + 1:] if l.strip()]
    return np.array([[c in BLOCKED for c in r] for r in rows], dtype=bool)


def load_scen(path, n):
    starts, goals = [], []
    with open(path) as f:
        for line in f:
            tok = line.strip().split("\t")
            if len(tok) < 9 or tok[0].startswith("version"):
                continue
            starts.append((int(tok[5]), int(tok[4])))
            goals.append((int(tok[7]), int(tok[6])))
    return np.array(starts[:n]), np.array(goals[:n])


def validate(paths, blocked, starts=None, goals=None, max_report=20):
    errors = []
    if paths.ndim != 3 or paths.shape[2] != 2 or paths.shape[0] < 1:
        return {"valid": False, "errors": [f"bad shape {paths.shape}"]}
    T, N, _ = paths.shape
    H, W = blocked.shape
    if starts is not None and not np.array_equal(paths[0], starts):
        bad = np.where(np.any(paths[0] != starts, axis=1))[0]
        errors.append(f"start mismatch for agents {bad[:10].tolist()}")
    r, c = paths[..., 0], paths[..., 1]
    oob = (r < 0) | (r >= H) | (c < 0) | (c >= W)
    if oob.any():
        t, i = np.argwhere(oob)[0]
        errors.append(f"out of bounds: agent {i} t={t}")
    else:
        obs = blocked[r, c]
        if obs.any():
            for t, i in np.argwhere(obs)[:max_report]:
                errors.append(f"obstacle: agent {i} t={t} at {tuple(paths[t, i])}")
    n_vertex = n_edge = n_jump = 0
    if T > 1:
        step = np.abs(np.diff(paths, axis=0)).sum(axis=2)
        jumps = np.argwhere(step > 1)
        n_jump = len(jumps)
        for t, i in jumps[:max_report]:
            errors.append(f"illegal move: agent {i} t={t}->{t+1}")
    for t in range(T):
        occ = {}
        for i in range(N):
            p = (int(paths[t, i, 0]), int(paths[t, i, 1]))
            if p in occ:
                n_vertex += 1
                if n_vertex <= max_report:
                    errors.append(f"vertex conflict t={t}: agents {occ[p]},{i} at {p}")
            else:
                occ[p] = i
        if t + 1 < T:
            moves = {}
            for i in range(N):
                u = (int(paths[t, i, 0]), int(paths[t, i, 1]))
                v = (int(paths[t + 1, i, 0]), int(paths[t + 1, i, 1]))
                if u != v:
                    moves[(u, v)] = i
            for (u, v), i in moves.items():
                j = moves.get((v, u))
                if j is not None and i < j:
                    n_edge += 1
                    if n_edge <= max_report:
                        errors.append(f"edge conflict t={t}->{t+1}: agents {i},{j} {u}<->{v}")
    at_goal = None
    if goals is not None:
        at_goal = int(np.all(paths[-1] == goals, axis=1).sum())
    return {"valid": not errors, "T": int(T), "N": int(N), "vertex_conflicts": n_vertex,
            "edge_conflicts": n_edge, "illegal_moves": n_jump, "agents_at_goal_final": at_goal,
            "errors": errors[:max_report]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths")
    ap.add_argument("--mapFile", required=True)
    ap.add_argument("--scenFile")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    paths = np.load(a.paths)
    blocked = load_map(a.mapFile)
    starts = goals = None
    if a.scenFile:
        starts, goals = load_scen(a.scenFile, paths.shape[1])
    res = validate(paths, blocked, starts, goals)
    print(json.dumps(res) if a.json else res)
    sys.exit(0 if res["valid"] else 1)


if __name__ == "__main__":
    main()

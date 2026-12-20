"""Independent validator for large-agent (square footprint) one-shot solutions, (T, N, 2) anchors.

Does not import the solver. Conflict semantics follow the upstream large-agent definitions
(vertex = footprint overlap at the same timestep; edge/swap = i's new footprint overlaps j's old one
AND j's new footprint overlaps i's old one), which is what upstream verify_no_conflicts checks.

Checks: shape; starts; footprint in bounds and obstacle-free; unit moves or waits of the anchor;
no vertex conflict; no swap conflict; (reported) agents at goal.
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
    starts, goals, sizes = [], [], []
    with open(path) as f:
        for line in f:
            tok = line.strip().split("\t")
            if len(tok) < 9 or tok[0].startswith("version"):
                continue
            starts.append((int(tok[5]), int(tok[4])))
            goals.append((int(tok[7]), int(tok[6])))
            sizes.append(int(tok[9]) if len(tok) >= 10 else 1)
    return np.array(starts[:n]), np.array(goals[:n]), sizes[:n]


def overlap(a, sa, b, sb):
    return not (a[1] + sa <= b[1] or b[1] + sb <= a[1] or a[0] + sa <= b[0] or b[0] + sb <= a[0])


def validate(P, blocked, starts, goals, sizes):
    err = []
    T, N, _ = P.shape
    H, W = blocked.shape
    if not np.array_equal(P[0], starts):
        err.append("start mismatch")
    for i in range(N):
        s = sizes[i]
        r, c = P[:, i, 0], P[:, i, 1]
        if (r < 0).any() or (c < 0).any() or (r + s > H).any() or (c + s > W).any():
            err.append(f"agent {i} out of bounds")
            continue
        for t in range(T):
            if blocked[r[t]:r[t] + s, c[t]:c[t] + s].any():
                err.append(f"agent {i} footprint on obstacle t={t}")
                break
        d = np.abs(np.diff(P[:, i, :], axis=0)).sum(axis=1)
        if (d > 1).any():
            err.append(f"agent {i} illegal move t={int(np.argmax(d > 1))}")
    for t in range(T):
        occ = -np.ones((H, W), dtype=np.int64)
        for i in range(N):
            r, c = P[t, i]
            s = sizes[i]
            blk = occ[r:r + s, c:c + s]
            if (blk >= 0).any():
                j = int(blk[blk >= 0][0])
                err.append(f"vertex conflict t={t} agents {j},{i}")
            occ[r:r + s, c:c + s] = np.where(blk >= 0, blk, i)
        if t + 1 < T:
            for i in range(N):
                r, c = P[t + 1, i]
                s = sizes[i]
                cand = set(int(x) for x in np.unique(occ[r:r + s, c:c + s]) if x >= 0 and x != i)
                for j in cand:
                        if overlap(P[t + 1, j], sizes[j], P[t, i], s) and overlap(P[t + 1, i], s, P[t, j], sizes[j]) \
                                and not np.array_equal(P[t, i], P[t + 1, i]) and not np.array_equal(P[t, j], P[t + 1, j]):
                            err.append(f"swap conflict t={t}->{t + 1} agents {i},{j}")
        if len(err) > 20:
            break
    at_goal = int(np.all(P[-1] == goals, axis=1).sum())
    return {"valid": not err, "errors": err[:20], "T": int(T), "N": int(N), "agents_at_goal": at_goal}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths")
    ap.add_argument("--mapFile", required=True)
    ap.add_argument("--scenFile", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    P = np.load(a.paths)
    starts, goals, sizes = load_scen(a.scenFile, P.shape[1])
    res = validate(P, load_map(a.mapFile), starts, goals, sizes)
    print(json.dumps(res))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())

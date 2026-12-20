"""Unit tests for the safe-restoration predicate (R0-R4) and its helpers.

Agent ids follow upstream conventions (np.int64 in reservation tables).
Grid: 5x5 free; cells are (row, col). Window w = 3.
"""
import os
import random
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import mdpibt_loader  # noqa: E402
from selective_mdpibt import (StashEntry, check_restorable, conflicts_with_table,  # noqa: E402
                              hard_descendants, make_temp_member, path_conflict)

M = mdpibt_loader.load_original()


def table(paths):
    """paths: {agent: [cells]} -> upstream-style reservation dict."""
    r = {}
    for a, p in paths.items():
        M.add_path_to_reservations(r, a, p)
    return r


def layout(starts, shape=(5, 5)):
    lay = np.full(shape, -1, dtype=np.int64)
    for a, (r, c) in starts.items():
        lay[r, c] = np.int64(a)
    return lay


def entry(d, path, parents=(), seq=0):
    return StashEntry(d, path, [path], 1, seq, frozenset(parents))


def run(e, *, starts, planned, safe, forced=(), member=lambda o: False, bump=1000, policy="cascade"):
    return check_restorable(
        e, policy=policy, start_pos=starts[e.agent_id], agent_paths=planned,
        reservations=table(planned), safe_reservations=table(safe),
        curr_map_layout=layout(starts), forced_wait_agents=set(forced),
        temp_member=member, max_bump_agents=bump)


# Base scenario: parent p=0 starts (0,0); child d=1 starts (2,2).
STARTS = {0: (0, 0), 1: (2, 2), 2: (4, 4), 3: (4, 0), 4: (0, 4)}
SAFE = {a: [s] * 3 for a, s in STARTS.items()}  # everybody waits (I0 holds)
D_PATH = [(2, 3), (2, 4), (3, 4)]


def test_compatible_plan_is_restored():
    planned = {0: [(1, 0), (2, 0), (3, 0)]}  # new parent path far from d
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=STARTS, planned=planned, safe=SAFE)
    assert ok and why == "restored"


def test_vertex_conflict_with_new_parent_path_rejects():
    starts = dict(STARTS); starts[0] = (1, 3)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned = {0: [(1, 4), (2, 4), (2, 4)]}  # parent at (2,4) at t=2 == d's cell at t=2
    assert path_conflict(planned[0], starts[0], D_PATH, starts[1])
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe)
    assert not ok and why == "R1_reservation_conflict"


def test_swap_conflict_with_new_parent_path_rejects():
    # d: (2,3)->(2,4) between t=1 and t=2; parent: (2,4)->(2,3) at the same step.
    starts = dict(STARTS); starts[0] = (1, 4)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned = {0: [(2, 4), (2, 3), (1, 3)]}
    assert path_conflict(planned[0], starts[0], D_PATH, starts[1])
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe)
    assert not ok and why == "R1_reservation_conflict"


def test_swap_at_first_step_uses_t0_layout():
    # parent starts at (2,3), moves to (2,2) at t=1 while d moves (2,2)->(2,3)
    starts = dict(STARTS); starts[0] = (2, 3)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned = {0: [(2, 2), (1, 2), (0, 2)]}
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe)
    assert not ok and why == "R1_reservation_conflict"


def test_following_conflict_is_not_a_conflict():
    # parent enters d's previous cell after d left it: legal (no vertex, no swap)
    starts = dict(STARTS); starts[0] = (2, 1)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned = {0: [(2, 2), (2, 3), (1, 3)]}
    assert not path_conflict(planned[0], starts[0], D_PATH, starts[1])
    ok, _ = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe)
    assert ok


def test_multiple_parents_compatible_with_one_parent_only_rejects():
    # d has hard parents p=0 (replanned, compatible) and q=3 (still planned, conflicting)
    planned = {0: [(1, 0), (2, 0), (3, 0)], 3: [(3, 4)] + [(3, 4)] * 2}
    starts = dict(STARTS); starts[3] = (4, 4); starts[2] = (4, 1)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned[3] = [(3, 4), (3, 4), (3, 4)]  # occupies (3,4) at t=3 == d's t=3
    ok, why = run(entry(1, D_PATH, parents=[0, 3]), starts=starts, planned=planned, safe=safe)
    assert not ok and why == "R1_reservation_conflict"


def test_multiple_parents_all_compatible_restores():
    starts = dict(STARTS); starts[3] = (4, 3); starts[2] = (4, 1)
    safe = {a: [s] * 3 for a, s in starts.items()}
    planned = {0: [(1, 0), (2, 0), (3, 0)], 3: [(4, 3), (4, 3), (4, 3)]}
    ok, _ = run(entry(1, D_PATH, parents=[0, 3]), starts=starts, planned=planned, safe=safe)
    assert ok


def test_cascade_requires_every_stashed_hard_parent_planned():
    # second stash-time parent (agent 3) was cleared and not restored
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    e = entry(1, D_PATH, parents=[0, 3])
    ok, why = run(e, starts=STARTS, planned=planned, safe=SAFE, policy="cascade")
    assert not ok and why == "R4_parent_not_planned"
    ok, _ = run(e, starts=STARTS, planned=planned, safe=SAFE, policy="independent")
    assert ok  # the ablation policy only needs R0-R3


def test_descendant_of_non_restored_agent_is_not_preserved_under_cascade():
    # chain p=0 -> c=1 -> g=4 ; c rejected (not in planned) => g rejected by R4
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    g = entry(4, [(0, 4), (0, 4), (0, 4)], parents=[1], seq=5)
    ok, why = run(g, starts=STARTS, planned=planned, safe=SAFE)
    assert not ok and why == "R4_parent_not_planned"


def test_R0_already_replanned_or_forced():
    planned = {0: [(1, 0), (2, 0), (3, 0)], 1: [(2, 2)] * 3}
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=STARTS, planned=planned, safe=SAFE)
    assert not ok and why == "R0_already_planned"
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=STARTS, planned=planned, safe=SAFE, forced=[1])
    assert not ok and why == "R0_forced"


def test_R2_protected_safe_path_rejects():
    # agent 2 (unplanned) has a safe path through (3,4) at t=3 and is "higher priority" (in T)
    starts = dict(STARTS); starts[2] = (3, 3)
    safe = {a: [s] * 3 for a, s in starts.items()}
    safe[2] = [(3, 3), (3, 3), (3, 4)]
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe,
                  member=lambda o: int(o) == 2)
    assert not ok and why == "R2_protected_safe_path"
    # not protected => allowed, but it is a bump (counted by R3)
    ok, _ = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe, bump=1)
    assert ok
    ok, why = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe, bump=0)
    assert not ok and why == "R3_bump_bound"


def test_planned_agents_safe_paths_do_not_count_as_bumps():
    starts = dict(STARTS); starts[2] = (3, 3)
    safe = {a: [s] * 3 for a, s in starts.items()}
    safe[2] = [(3, 3), (3, 3), (3, 4)]
    planned = {0: [(1, 0), (2, 0), (3, 0)], 2: [(4, 3), (4, 2), (4, 1)]}
    ok, _ = run(entry(1, D_PATH, parents=[0]), starts=starts, planned=planned, safe=safe, bump=0)
    assert ok


def test_restoration_does_not_mutate_tables():
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    res, sres = table(planned), table(SAFE)
    res0, sres0 = dict(res), dict(sres)
    check_restorable(entry(1, D_PATH, parents=[0]), policy="cascade", start_pos=STARTS[1],
                     agent_paths=planned, reservations=res, safe_reservations=sres,
                     curr_map_layout=layout(STARTS), forced_wait_agents=set(),
                     temp_member=lambda o: False, max_bump_agents=1)
    assert res == res0 and sres == sres0


# ---------------------------------------------------------------- equivalence with upstream checks

def _rand_instance(rng, n=6, H=5, W=5, w=3):
    cells = [(r, c) for r in range(H) for c in range(W)]
    starts = dict(enumerate(rng.sample(cells, n)))

    def walk(s):
        p, cur = [], s
        for _ in range(w):
            dr, dc = rng.choice([(0, 1), (1, 0), (-1, 0), (0, -1), (0, 0)])
            nxt = (min(H - 1, max(0, cur[0] + dr)), min(W - 1, max(0, cur[1] + dc)))
            p.append(nxt); cur = nxt
        return p
    return starts, {a: walk(s) for a, s in starts.items()}


def test_conflicts_with_table_matches_upstream_check_path_collision():
    rng = random.Random(1)
    for _ in range(3000):
        starts, paths = _rand_instance(rng)
        me = 0
        others = {a: p for a, p in paths.items() if a != me}
        # build table without vertex-duplicate overwrites to mimic a conflict-free reservation table
        tab, ok = {}, True
        for a, p in others.items():
            for t, c in enumerate(p):
                if (t + 1, *c) in tab:
                    ok = False
                tab[(t + 1, *c)] = np.int64(a)
        if not ok:
            continue
        lay = layout(starts)
        up = M.check_path_collision(paths[me], me, starts[me], tab, None, lay)
        mine = conflicts_with_table(paths[me], me, starts[me], tab, lay)
        assert set(map(int, up)) == set(map(int, mine))
        # and both agree with the first-principles definition
        truth = {a for a, p in others.items() if path_conflict(paths[me], starts[me], p, starts[a])}
        assert set(map(int, mine)) == truth


def test_R2_membership_matches_upstream_temp_reservations():
    """R2 via owner-filtered lookups == upstream find_best_path temp_reservations construction."""
    rng = random.Random(2)
    from collections import defaultdict
    checked = 0
    for _ in range(2000):
        starts, paths = _rand_instance(rng, n=7)
        safe = dict(paths)
        tab, ok = {}, True
        for a, p in safe.items():
            for t, c in enumerate(p):
                ok &= (t + 1, *c) not in tab
                tab[(t + 1, *c)] = np.int64(a)
        if not ok:
            continue
        d = 0
        cand = _rand_instance(rng, n=1)[1][0]
        cand = paths[d] if rng.random() < 0.3 else cand
        planned = {a: safe[a] for a in range(1, 7) if rng.random() < 0.3}
        prank = {a: i for i, a in enumerate(rng.sample(range(7), 7))}
        cur_rank = rng.randrange(7)
        counters = defaultdict(int, {a: rng.choice([0, 5, 100]) for a in range(7)})
        visited = {a for a in range(7) if rng.random() < 0.5}
        for strat in ("EPIBT", "PIBT"):
            # upstream construction (copied from find_best_path l.450-480)
            temp = {}
            for o, op in safe.items():
                if o == d or o in planned:
                    continue
                if strat == "EPIBT":
                    take = prank[o] < cur_rank or counters[o] >= 100
                else:
                    take = o in visited or counters[o] >= 100
                if take:
                    for t, c in enumerate(op):
                        temp[(t + 1, *c)] = o
            up = M.check_path_collision(cand, d, starts[d], {}, temp, layout(starts))
            member = make_temp_member(strat, d, prank, cur_rank, counters, 100, planned, visited)
            mine = conflicts_with_table(cand, d, starts[d], tab, layout(starts), owner_ok=member)
            assert set(map(int, up)) == set(map(int, mine))
            checked += 1
    assert checked > 500


# ---------------------------------------------------------------- dependency graph helpers

def _graph(edges, n):
    nodes = {i: M.AgentNode(i) for i in range(n)}
    for u, v in edges:
        nodes[u].add_child(nodes[v]); nodes[v].add_parent(nodes[u])
    return nodes


def test_hard_descendants_multiple_branches_and_diamond():
    #      0
    #     / \
    #    1   2        branch 1: 1->3 ; branch 2: 2->3 (diamond), 2->4
    #     \ / \
    #      3   4
    g = _graph([(0, 1), (0, 2), (1, 3), (2, 3), (2, 4)], 6)
    desc = [n.agent_id for n in hard_descendants(g[0])]
    assert sorted(desc) == [1, 2, 3, 4] and len(desc) == 4  # 3 reported once
    assert [n.agent_id for n in hard_descendants(g[2])] == [3, 4]
    assert hard_descendants(g[5]) == []


def test_upstream_clear_subtree_invalidates_whole_subtree_and_promotes_soft():
    """Documents the conservative upstream behaviour that selective restoration falls back to."""
    g = _graph([(0, 1), (0, 2), (1, 3)], 6)
    g[3].add_soft_parent(g[5])  # 5 planned after 3 and hit 3's safe path
    paths = {i: [(0, i)] * 3 for i in range(6)}
    res = table(paths)
    q = M.AgentQueue()
    visited = set(range(6))
    # 9 is a second, still-planned hard parent of 2 (multi-parent)
    g[9] = M.AgentNode(9); g[9].add_child(g[2]); g[2].add_parent(g[9])
    q.clear_subtree(paths, g[0], g, res, {}, visited)
    assert set(paths) == {4, 5}  # 0,1,2,3 lost their plans
    assert g[3].soft_parents == [] and g[5] in g[3].parents  # soft -> hard
    queued = {n.agent_id for n in q.queue}
    assert queued == {2, 3}  # 2 keeps hard parent 9; 3 got hard parent 5
    assert all(k[0] != 1 or v in (4, 5) for k, v in res.items())


# ---------------------------------------------------------------- R5 (rooted policy, added after the S1 liveness finding)

def test_R5_rooted_restores_only_queued_agents():
    planned = {0: [(1, 0), (2, 0), (3, 0)]}
    e = entry(1, D_PATH, parents=[0])
    res, sres = table(planned), table(SAFE)
    kw = dict(start_pos=STARTS[1], agent_paths=planned, reservations=res, safe_reservations=sres,
              curr_map_layout=layout(STARTS), forced_wait_agents=set(), temp_member=lambda o: False,
              max_bump_agents=1000)
    ok, why = check_restorable(e, policy="rooted", in_queue=False, **kw)
    assert not ok and why == "R5_not_queued"
    ok, why = check_restorable(e, policy="rooted", in_queue=True, **kw)
    assert ok
    # R5 does not replace R4: a queued agent whose stash-time parent is not planned is still rejected
    e2 = entry(1, D_PATH, parents=[0, 3])
    ok, why = check_restorable(e2, policy="rooted", in_queue=True, **kw)
    assert not ok and why == "R4_parent_not_planned"
    # cascade (v1) ignores queue membership
    ok, _ = check_restorable(e, policy="cascade", in_queue=False, **kw)
    assert ok

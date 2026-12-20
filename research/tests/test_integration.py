"""Integration tests: run full simulations of every variant on small dense instances
with the runtime invariant checker on (I1, I2, reservation-table consistency, queue
sanity checked before every queue iteration and at every component end), then
validate every solution with the independent validator.
"""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import mdpibt_loader  # noqa: E402
import instrumentation  # noqa: E402
import selective_mdpibt  # noqa: E402
from validate_solution import validate  # noqa: E402

MAPS = os.path.join(HERE, "..", "..", "oneshot", "maps", "small")


def simulate(map_name, scen, n, *, restore, cache, bump, strat="EPIBT", max_replans=100,
             seed=0, steps=None, check=True, parent_strat="10", rooted_check=None):
    M = mdpibt_loader.load_original()
    M.tqdm = lambda total=None: SimpleNamespace(update=lambda *a: None, close=lambda: None)
    stats = instrumentation.Stats()
    instrumentation.instrument(M, stats)
    if rooted_check is None:  # I3 is asserted for the upstream logic and for the rooted policy
        rooted_check = check and restore in ("none", "rooted")
    cfg = selective_mdpibt.Config(restore=restore, cache=cache, check_invariants=check, check_rootedness=rooted_check)
    instrumentation.set_inner_winPIBTPro(M, selective_mdpibt.make_winPIBTPro(M, cfg, stats))
    grid = M.parse_map_file(os.path.join(MAPS, "maps", map_name + ".map"))
    starts, goals = M.parse_scene(os.path.join(MAPS, "mapf-scen-random", f"{map_name}-random-{scen}.scen"))
    starts, goals = starts[:n], goals[:n]
    dists = [M.compute_distances_bfs(grid, tuple(g)) for g in goals]
    np.random.seed(seed); M.random.seed(seed)
    args = SimpleNamespace(window_size=3, max_replans=max_replans, commit_steps=1,
                           max_bump_agents=bump, find_path_strat=strat, allow_replan_l2h=True,
                           parent_selection_strat=parent_strat, timeLimit=0)
    sol, cost, mk, at_goal, success, _, _ = M.simulate(grid, dists, starts, goals, steps or 60, args)
    v = validate(sol, grid.astype(bool), starts, goals)
    return stats, v, success


CASES = [
    # map, scen, n, bump, strat
    ("empty-8-8", 1, 28, 1000, "EPIBT"),
    ("empty-8-8", 2, 32, 3, "EPIBT"),
    ("random-32-32-20", 1, 120, 1000, "EPIBT"),
    ("empty-8-8", 3, 28, 1000, "PIBT"),
    ("maze-32-32-2", 1, 60, 1000, "EPIBT"),
]


@pytest.mark.parametrize("restore,cache", [("none", False), ("none", True), ("rooted", False), ("rooted", True),
                                           ("cascade", False), ("independent", False)])
@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c[0]}-s{c[1]}-n{c[2]}-b{c[3]}-{c[4]}")
def test_invariants_and_validity(case, restore, cache):
    m, s, n, b, strat = case
    stats, v, _ = simulate(m, s, n, restore=restore, cache=cache, bump=b, strat=strat)
    assert v["valid"], v["errors"]
    assert stats.c["invariant_checks"] > 0


def test_fallback_path_with_tiny_replan_budget():
    """max_replans=2 forces many safe-path fallbacks (multi-parent clears) in every variant."""
    for restore in ("none", "rooted", "cascade", "independent"):
        stats, v, _ = simulate("empty-8-8", 1, 32, restore=restore, cache=True, bump=1000, max_replans=2)
        assert v["valid"], v["errors"]
        assert stats.c["fallbacks"] > 0


def test_selective_restores_and_rejects_in_dense_instances():
    """Evidence that both branches (preserve / conservative invalidate) are exercised."""
    tot = {}
    for case in CASES[:3]:
        m, s, n, b, strat = case
        stats, v, _ = simulate(m, s, n, restore="rooted", cache=False, bump=b, strat=strat, check=False)
        assert v["valid"]
        for k, val in stats.c.items():
            tot[k] = tot.get(k, 0) + val
    assert tot.get("stashed", 0) > 0
    assert tot.get("preserved_plans", 0) > 0, tot
    assert tot.get("restore_R1_reservation_conflict", 0) > 0, tot
    # every stash entry is accounted for exactly once
    assert tot["stashed"] == tot.get("restore_attempts", 0) + tot.get("stash_discarded_at_component_end", 0) \
        + tot.get("stash_overwritten", 0), tot
    reasons = {k: v for k, v in tot.items() if k.startswith("restore_") and k != "restore_attempts"
               and k != "restore_checks"}
    assert sum(reasons.values()) == tot["restore_attempts"], reasons
    print("\nrestoration outcome coverage:", reasons)


def test_restore_none_without_cache_matches_upstream_paths():
    """In-process version of the copy-equivalence check, with the invariant checker on."""
    M = mdpibt_loader.load_original()
    M.tqdm = lambda total=None: SimpleNamespace(update=lambda *a: None, close=lambda: None)
    grid = M.parse_map_file(os.path.join(MAPS, "maps", "empty-8-8.map"))
    starts, goals = M.parse_scene(os.path.join(MAPS, "mapf-scen-random", "empty-8-8-random-1.scen"))
    starts, goals = starts[:28], goals[:28]
    dists = [M.compute_distances_bfs(grid, tuple(g)) for g in goals]
    args = SimpleNamespace(window_size=3, max_replans=100, commit_steps=1, max_bump_agents=1000,
                           find_path_strat="EPIBT", allow_replan_l2h=True, parent_selection_strat="10", timeLimit=0)
    np.random.seed(0); M.random.seed(0)
    ref = M.simulate(grid, dists, starts, goals, 60, args)[0]
    stats, _, _ = None, None, None
    M2 = mdpibt_loader.load_original()
    M2.tqdm = M.tqdm
    st = instrumentation.Stats(); instrumentation.instrument(M2, st)
    instrumentation.set_inner_winPIBTPro(M2, selective_mdpibt.make_winPIBTPro(
        M2, selective_mdpibt.Config(restore="none", cache=False, check_invariants=True), st))
    np.random.seed(0); M2.random.seed(0)
    out = M2.simulate(grid, dists, starts, goals, 60, args)[0]
    assert np.array_equal(ref, out)
    assert st.c["clear_subtree_calls"] > 0


def test_rooted_policy_never_restores_unqueued_agents():
    stats, v, _ = simulate("random-32-32-20", 1, 120, restore="rooted", cache=False, bump=1000)
    assert v["valid"]
    assert stats.c.get("restored_not_in_queue", 0) == 0 and stats.c.get("restored_without_hard_parent", 0) == 0
    assert stats.c.get("I3_violations", 0) == 0


def test_cascade_v1_policy_can_break_rootedness():
    """Documents the S1 liveness finding: v1 restores agents upstream would leave unplanned (I3 violations)."""
    stats, v, _ = simulate("random-32-32-20", 1, 120, restore="cascade", cache=False, bump=1000, rooted_check=False)
    assert v["valid"]
    assert stats.c.get("restored_not_in_queue", 0) > 0

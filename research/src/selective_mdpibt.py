"""Conflict-explanation-guided selective replanning for one-shot MD-PIBT.

make_winPIBTPro(M, cfg, stats) returns a drop-in replacement for the upstream
M.winPIBTPro.  The body is a line-by-line copy of upstream winPIBTPro
(oneshot/MD-PIBT/MDPIBT.py l.507-690, commit 650da4d) with three hooks:

  H1 candidate-list cache   (cfg.cache)            -- see 01_formal_preservation_conditions.md §4
  H2 stash before clear     (cfg.restore != none)  -- §2
  H3 restore after trigger  (cfg.restore != none)  -- §2.1, conditions R0-R4

With cfg.restore == "none" and cfg.cache == False the function must reproduce the
upstream exactly (verified on full path arrays, see tests and verify scripts).
All helpers (find_best_path, check_path_collision, AgentQueue, ...) are looked up
on the module instance M at call time, so instrumentation applies equally.
"""
from collections import defaultdict
from dataclasses import dataclass
import time

import numpy as np


@dataclass
class Config:
    restore: str = "rooted"    # none | rooted (R0-R5, default) | cascade (R0-R4, v1) | independent (R0-R3)
    cache: bool = False
    check_invariants: bool = False  # test-only: assert I1/I2 (+ record edge asymmetry) after every step
    check_rootedness: bool = False  # test-only: also assert I3 (every planned non-root, non-forced agent has a hard parent)


@dataclass
class StashEntry:
    agent_id: int
    path: list
    all_paths: list
    path_attempts: int
    seq: int
    hard_parents: frozenset


# --------------------------------------------------------------------------
# Restoration predicate (pure w.r.t. its inputs; unit-tested directly)
# --------------------------------------------------------------------------

def conflicts_with_table(path, agent_id, start_pos, table, curr_map_layout, owner_ok=None):
    """Set of agents in `table` ((t,r,c)->agent) whose path conflicts with `path`
    (vertex or swap), restricted to owners for which owner_ok(owner) is True.
    Same conflict semantics as upstream check_path_collision, O(w) lookups."""
    me = np.int64(agent_id)
    out = set()
    prev = tuple(start_pos)
    for t, nxt in enumerate(path):
        abs_t = t + 1
        o = table.get((abs_t, nxt[0], nxt[1]))
        if o is not None and o != me and (owner_ok is None or owner_ok(o)):
            out.add(o)
        o = table.get((abs_t, prev[0], prev[1]))
        if o is not None and o != me and (owner_ok is None or owner_ok(o)):
            if abs_t == 1:
                swap = curr_map_layout is not None and curr_map_layout[nxt[0], nxt[1]] == o
            else:
                swap = table.get((abs_t - 1, nxt[0], nxt[1])) == o
            if swap:
                out.add(o)
        prev = (nxt[0], nxt[1])
    return out


def check_restorable(entry, *, policy, start_pos, agent_paths, reservations, safe_reservations,
                     curr_map_layout, forced_wait_agents, temp_member, max_bump_agents, M=None, stats=None,
                     in_queue=None):
    """Return (ok, reason). Conditions R0-R5 of 01_formal_preservation_conditions.md §2.1 / §6."""
    d = entry.agent_id
    # R0: stale entry / forced agent
    if d in agent_paths:
        return False, "R0_already_planned"
    if d in forced_wait_agents:
        return False, "R0_forced"
    # R5 (rooted): only agents the upstream is about to re-plan itself (queued => has a hard parent in P)
    if policy == "rooted" and not in_queue:
        return False, "R5_not_queued"
    # R4 (cascade, rooted): every stash-time hard parent must be planned now
    if policy in ("cascade", "rooted"):
        for h in entry.hard_parents:
            if h not in agent_paths:
                return False, "R4_parent_not_planned"
    # R1: against the whole current reservation table (all planned agents, incl. new parent path)
    if M is not None and stats is not None:
        prev, stats.ctx = stats.ctx, "restore"
        try:
            coll = M.check_path_collision(entry.path, d, start_pos, reservations, None, curr_map_layout)
        finally:
            stats.ctx = prev
    else:
        coll = conflicts_with_table(entry.path, d, start_pos, reservations, curr_map_layout)
    if coll:
        return False, "R1_reservation_conflict"
    # R2: search constraints (safe paths of agents in T(d, state))
    if conflicts_with_table(entry.path, d, start_pos, safe_reservations, curr_map_layout,
                            owner_ok=temp_member):
        return False, "R2_protected_safe_path"
    # R3: bump bound over unplanned safe paths
    bumped = conflicts_with_table(entry.path, d, start_pos, safe_reservations, curr_map_layout,
                                  owner_ok=lambda o: o not in agent_paths)
    if len(bumped) > max_bump_agents:
        return False, "R3_bump_bound"
    return True, "restored"


def make_temp_member(find_path_strat, d, priority_rank, cur_rank, agent_counters, max_replans,
                     agent_paths, visited_agents):
    """Membership predicate of T(d, state): the agents whose safe paths upstream
    find_best_path places in temp_reservations (l.456-480)."""
    def member(o):
        o = int(o)
        if o == d or o in agent_paths:
            return False
        maxed = agent_counters[o] >= max_replans
        if find_path_strat == "EPIBT":
            return priority_rank[o] < cur_rank or maxed
        if find_path_strat == "PIBT":
            return o in visited_agents or maxed
        return False
    return member


def hard_descendants(agent):
    """All nodes reachable from `agent` via hard child edges (excluding agent), in DFS order."""
    seen, out, stack = {id(agent)}, [], list(agent.children)[::-1]
    while stack:
        n = stack.pop()
        if id(n) in seen:
            continue
        seen.add(id(n))
        out.append(n)
        stack.extend(list(n.children)[::-1])
    return out


def path_conflict(pa, sa, pb, sb):
    """Conf(pa, pb) of §1 with explicit starts; independent of the reservation tables."""
    prev_a, prev_b = tuple(sa), tuple(sb)
    for x, y in zip(pa, pb):
        x, y = tuple(x), tuple(y)
        if x == y or (prev_a == y and x == prev_b):
            return True
        prev_a, prev_b = x, y
    return False


def invariant_violations(agent_paths, safe_paths, starts, queue_ids, root_nodes_dict):
    """I1 and I2 of §1.3, checked from first principles (not via reservation tables)."""
    v = []
    P = list(agent_paths)
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            if path_conflict(agent_paths[a], starts[a], agent_paths[b], starts[b]):
                v.append(("I1", int(a), int(b)))
    for a in P:
        for b in safe_paths:
            if b == a or b in agent_paths:
                continue
            if path_conflict(agent_paths[a], starts[a], safe_paths[b], starts[b]):
                node = root_nodes_dict[b]
                has_edge = any(p.agent_id == a for p in node.parents)
                if not has_edge or b not in queue_ids:
                    v.append(("I2", int(a), int(b), has_edge, b in queue_ids))
    return v


def edge_asymmetries(root_nodes_dict):
    out = []
    for n in root_nodes_dict.values():
        for p in n.parents:
            if not any(c is n for c in p.children):
                out.append((int(p.agent_id), int(n.agent_id)))
    return out


# --------------------------------------------------------------------------
# Window planner
# --------------------------------------------------------------------------

def make_winPIBTPro(M, cfg, stats):
    def winPIBTPro(grid_map, distances_all_agents, current_positions, goal_locations,
                   agent_priorities, window_size, max_replans, safe_paths,
                   max_bump_agents=1, find_path_strat='EPIBT',
                   allow_replan_l2h=True, parent_selection_strat="10"):
        random = M.random
        num_agents = len(current_positions)
        agent_counters = defaultdict(int)
        agent_queue = M.AgentQueue()
        forced_wait_agents = set()

        curr_map_layout = np.full(grid_map.shape, -1, dtype=np.int64)
        for i in range(num_agents):
            r, c = current_positions[i]
            curr_map_layout[r, c] = np.int64(i)

        safe_reservations = {}
        for i in range(num_agents):
            M.add_path_to_reservations(safe_reservations, i, safe_paths[i])

        agent_ids = np.arange(num_agents)
        agent_order = np.lexsort((agent_ids, -agent_priorities))

        root_nodes = [M.AgentNode(agent_id) for agent_id in agent_order]
        root_nodes_dict = {node.agent_id: node for node in root_nodes}
        priority_rank = {agent_id: i for i, agent_id in enumerate(agent_order)}

        selective = cfg.restore != "none"
        cand_cache = {}  # H1: agent_id -> candidate list (valid for this window: start fixed)

        for idx in range(len(agent_order)):
            if agent_counters[root_nodes[idx].agent_id] == 0:
                agent_queue.insert_front(root_nodes[idx])

            cur_rank = priority_rank[root_nodes[idx].agent_id]

            reservations = {}
            agent_paths = {}
            visited_agents = set()
            seq_of = {}          # agent_id -> acceptance sequence number in this component
            seq_counter = [0]
            pending = {}         # agent_id -> StashEntry
            triggers = set()     # agents whose next successful acceptance triggers restoration

            def accept(cur_agent, path, cur_start_loc):
                """Upstream l.623-677, unchanged logic; shared by planning and restoration."""
                unplanned_hard_conflicts = []
                planned_soft_conflicts = []
                prev = tuple(cur_start_loc)
                cur_agent_id_np = np.int64(cur_agent.agent_id)
                for t, nxt in enumerate(path):
                    abs_t = t + 1
                    nxt_tuple = (nxt[0], nxt[1])
                    if (abs_t, nxt[0], nxt[1]) in safe_reservations:
                        other_id = safe_reservations[(abs_t, nxt[0], nxt[1])]
                        if other_id != cur_agent_id_np:
                            if other_id in agent_paths:
                                if other_id not in planned_soft_conflicts:
                                    planned_soft_conflicts.append(other_id)
                            else:
                                if other_id not in unplanned_hard_conflicts:
                                    unplanned_hard_conflicts.append(other_id)
                    res_agent = safe_reservations.get((abs_t, prev[0], prev[1]))
                    if res_agent is not None and res_agent != cur_agent_id_np:
                        is_swap = False
                        if abs_t == 1:
                            if curr_map_layout[nxt[0], nxt[1]] == res_agent: is_swap = True
                        else:
                            if safe_reservations.get((abs_t-1, nxt[0], nxt[1])) == res_agent: is_swap = True
                        if is_swap:
                            if res_agent in agent_paths:
                                if res_agent not in planned_soft_conflicts:
                                    planned_soft_conflicts.append(res_agent)
                            else:
                                if res_agent not in unplanned_hard_conflicts:
                                    unplanned_hard_conflicts.append(res_agent)
                    prev = nxt_tuple
                for other_id in planned_soft_conflicts:
                    other_node = root_nodes_dict[other_id]
                    other_node.add_soft_parent(cur_agent)
                if unplanned_hard_conflicts:
                    for other_id in unplanned_hard_conflicts:
                        other_node = root_nodes_dict[other_id]
                        cur_agent.add_child(other_node)
                        other_node.add_parent(cur_agent)
                        agent_queue.insert_back(other_node)
                agent_paths[cur_agent.agent_id] = path
                M.add_path_to_reservations(reservations, cur_agent.agent_id, path)
                agent_queue.remove_agent(cur_agent)
                seq_of[cur_agent.agent_id] = seq_counter[0]
                seq_counter[0] += 1

            def stash_subtree(p_node):
                """H2: record descendants' plans before the unchanged upstream clear."""
                for d in hard_descendants(p_node):
                    did = d.agent_id
                    if cfg.cache and d.all_paths:
                        cand_cache[did] = d.all_paths
                    if not selective:
                        continue
                    if did in agent_paths and did not in forced_wait_agents and did in seq_of:
                        if did in pending:
                            stats.c["stash_overwritten"] += 1
                        pending[did] = StashEntry(did, agent_paths[did], d.all_paths, d.path_attempts,
                                                  seq_of[did], frozenset(x.agent_id for x in d.parents))
                        stats.c["stashed"] += 1

            def clear(p_node):
                if selective or cfg.cache:
                    stash_subtree(p_node)
                agent_queue.clear_subtree(agent_paths, p_node, root_nodes_dict, reservations, priority_rank, visited_agents)

            def restore_pass():
                """H3: attempt each pending entry once, in acceptance order (Lemma 2.2)."""
                t0 = time.perf_counter()
                for entry in sorted(pending.values(), key=lambda e: e.seq):
                    del pending[entry.agent_id]
                    d = entry.agent_id
                    stats.c["restore_attempts"] += 1
                    member = make_temp_member(find_path_strat, d, priority_rank, cur_rank, agent_counters,
                                              max_replans, agent_paths, visited_agents)
                    start = tuple(current_positions[d])
                    node = root_nodes_dict[d]
                    in_queue = any(n is node for n in agent_queue.queue)
                    ok, reason = check_restorable(
                        entry, in_queue=in_queue, policy=cfg.restore, start_pos=start, agent_paths=agent_paths,
                        reservations=reservations, safe_reservations=safe_reservations,
                        curr_map_layout=curr_map_layout, forced_wait_agents=forced_wait_agents,
                        temp_member=member, max_bump_agents=max_bump_agents, M=M, stats=stats)
                    stats.c["restore_" + reason] += 1
                    if not ok:
                        continue  # conservative: d stays exactly as upstream clear left it
                    # diagnostics only: was d queued (upstream would re-plan it) / does it have a hard parent?
                    stats.c["restored_in_queue" if in_queue else "restored_not_in_queue"] += 1
                    stats.c["restored_with_hard_parent" if node.parents else "restored_without_hard_parent"] += 1
                    if not node.parents:
                        stats.orphan_restored = getattr(stats, "orphan_restored", set()) | {int(d)}
                    accept(node, entry.path, start)
                    node.all_paths = entry.all_paths
                    node.path_attempts = entry.path_attempts
                    visited_agents.add(d)
                    stats.c["preserved_plans"] += 1
                stats.t["t_restore"] += time.perf_counter() - t0

            def check(where):
                starts = {i: tuple(current_positions[i]) for i in range(num_agents)}
                qids = {n.agent_id for n in agent_queue.queue}
                viol = invariant_violations(agent_paths, safe_paths, starts, qids, root_nodes_dict)
                stats.c["invariant_checks"] += 1
                expected = {}
                for a, pth in agent_paths.items():
                    M.add_path_to_reservations(expected, a, pth)
                if expected != reservations:
                    viol.append(("RES", "reservation table != table(agent_paths)"))
                if any(n.agent_id in agent_paths for n in list(agent_queue.queue)):
                    viol.append(("Q", "planned agent waiting in queue"))
                if viol:
                    raise AssertionError(f"invariant violated {where}: {viol[:5]}")
                stats.c["edge_asymmetries"] += len(edge_asymmetries(root_nodes_dict))
                orphans = [int(a) for a in agent_paths if a not in forced_wait_agents
                           and root_nodes_dict[a] is not root_nodes[idx] and not root_nodes_dict[a].parents]
                stats.c["I3_violations"] += len(orphans)
                if orphans and cfg.check_rootedness:
                    raise AssertionError(f"I3 violated {where}: planned agents without hard parent {orphans[:5]}")

            while agent_queue.queue:
                if cfg.check_invariants:
                    check("loop-top")
                cur_agent = agent_queue.queue[0]
                agent_counters[cur_agent.agent_id] += 1
                visited_agents.add(cur_agent.agent_id)

                path = None
                cur_start_loc = tuple(current_positions[cur_agent.agent_id])

                if not cur_agent.all_paths:
                    if cfg.cache and cur_agent.agent_id in cand_cache:
                        cur_agent.all_paths = cand_cache[cur_agent.agent_id]
                        stats.c["cache_hits"] += 1
                    else:
                        goal_pos = tuple(goal_locations[cur_agent.agent_id])
                        cur_agent.all_paths = M.enumerate_all_paths_window(
                            grid_map, cur_start_loc, goal_pos,
                            distances_all_agents[cur_agent.agent_id],
                            window_size)
                        if cfg.cache:
                            cand_cache[cur_agent.agent_id] = cur_agent.all_paths

                path = M.find_best_path(
                    cur_agent, cur_start_loc, priority_rank, cur_rank, agent_counters,
                    max_replans, safe_paths, agent_paths, reservations,
                    safe_reservations, curr_map_layout, max_bump_agents, find_path_strat,
                    allow_replan_l2h, visited_agents
                )

                if path is None:
                    strat1 = int(parent_selection_strat[0])
                    strat2 = int(parent_selection_strat[1])

                    if agent_counters[cur_agent.agent_id] < max_replans and allow_replan_l2h:
                        if cur_agent.parents:
                            if strat1 == 1:
                                p_to_replan = cur_agent.parents.pop()
                            elif strat1 == 2:
                                p_to_replan = random.choice(cur_agent.parents)
                            else:
                                p_to_replan = cur_agent.parents.popleft()

                            clear(p_to_replan)
                            agent_queue.insert_front(p_to_replan)
                            if selective:
                                triggers.add(p_to_replan.agent_id)
                        else:
                            stats.parentless_failure = {
                                "agent": int(cur_agent.agent_id), "is_component_root": bool(cur_agent is root_nodes[idx]),
                                "counter": int(agent_counters[cur_agent.agent_id]),
                                "path_attempts": int(cur_agent.path_attempts), "n_candidates": len(cur_agent.all_paths),
                                "planned_in_component": len(agent_paths),
                                "was_restored_without_hard_parent": int(cur_agent.agent_id) in getattr(stats, "orphan_restored", set()),
                                "planned_without_hard_parent": sum(1 for a in agent_paths if not root_nodes_dict[a].parents
                                                                   and root_nodes_dict[a] is not root_nodes[idx])}
                            M.pdb.set_trace()
                    else:
                        if cur_agent.parents:
                            if strat2 == 1:
                                main_p = cur_agent.parents.pop()
                            elif strat2 == 2:
                                main_p = random.choice(cur_agent.parents)
                            else:
                                main_p = cur_agent.parents.popleft()

                            clear(main_p)
                            for remaining_p in cur_agent.parents.copy():
                                clear(remaining_p)
                            agent_queue.insert_front(main_p)
                            if selective:
                                triggers.add(main_p.agent_id)

                        forced_wait_agents.add(cur_agent.agent_id)

                        if allow_replan_l2h:
                            path = safe_paths[cur_agent.agent_id]
                            agent_paths[cur_agent.agent_id] = path
                            M.add_path_to_reservations(reservations, cur_agent.agent_id, path)

                        if agent_queue.queue: agent_queue.remove_agent(cur_agent)
                    continue

                accept(cur_agent, path, cur_start_loc)

                if selective and cur_agent.agent_id in triggers:
                    triggers.discard(cur_agent.agent_id)
                    if pending:
                        restore_pass()

            if cfg.check_invariants:
                check("component-end")
            stats.c["stash_discarded_at_component_end"] += len(pending)

            current_batch_ids = [aid for aid in agent_paths]
            for aid in current_batch_ids:
                new_path = agent_paths[aid]
                old_safe_path = safe_paths[aid]
                M.remove_path_from_reservations(safe_reservations, aid, old_safe_path)
                safe_paths[aid] = new_path
                M.add_path_to_reservations(safe_reservations, aid, new_path)
                root_nodes_dict[aid].reset()

        return safe_paths, forced_wait_agents

    return winPIBTPro

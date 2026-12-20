"""Behaviour-preserving instrumentation of an MDPIBT module instance.

All counters are gathered by wrapping module-level functions / class methods of
a private module instance (see mdpibt_loader). Wrappers only observe arguments
and return values; they never alter them and never consume random numbers.

Counter definitions (per run, summed over all windows):
  windows                  calls of winPIBTPro (one per committed step)
  agent_iterations         times an agent was taken from the queue front (== sum of agent_counters increments)
  fbp_calls                calls of find_best_path
  fbp_failures             find_best_path returned None
  replan_requests          failures that asked a parent to replan (attempts left)
  fallbacks                failures resolved by forcing the safe path (attempts exhausted)
  candidate_evals          candidate paths tested against reservations (main check in find_best_path)
  bump_checks              candidates tested against safe reservations (bump bound)
  restore_checks           collision checks made by selective restoration (0 for original)
  collision_checks_total   every call of check_path_collision
  candidate_list_builds    calls of enumerate_all_paths_window (a "rebuild" if the agent had one before)
  candidate_list_rebuilds  builds for an agent that already had a list built in the same window
  candidate_paths_generated total paths returned by enumeration
  clear_subtree_calls      dependency invalidation operations (roots of clears)
  invalidated_agents       nodes visited by clear_subtree_recursive, excluding the clear root
  invalidated_planned      of those, agents that had a planned path when cleared (lost work)
  cleanup_node_ops         clear_subtree_recursive invocations (including roots)
  soft_to_hard_conversions soft parent links promoted to hard parents
  forced_wait_events       == fallbacks
  t_*                      wall time (perf_counter, seconds) spent inside wrapped functions
"""
import time
from collections import Counter


class Stats:
    def __init__(self):
        self.c = Counter()
        self.t = Counter()
        self.ctx = None          # caller context for collision-check attribution
        self.window_idx = -1
        self.built_this_window = set()
        self.planned_snapshot = None  # agent_paths dict visible during clears (set by winPIBTPro wrappers)

    def as_dict(self):
        d = dict(self.c)
        d.update({k: round(v, 6) for k, v in self.t.items()})
        return d


def instrument(M, stats):
    """Patch module instance M in memory. Returns stats."""
    orig_enum = M.enumerate_all_paths_window
    orig_check = M.check_path_collision
    orig_fbp = M.find_best_path
    orig_win = M.winPIBTPro
    AQ = M.AgentQueue
    orig_clear = AQ.clear_subtree
    orig_clear_rec = AQ.clear_subtree_recursive
    orig_soft = AQ.add_soft_dependencies
    orig_sim = M.simulate

    def enumerate_all_paths_window(grid_map, start, goal, distances, window_size, max_paths=625):
        t0 = time.perf_counter()
        r = orig_enum(grid_map, start, goal, distances, window_size, max_paths)
        stats.t["t_enumerate"] += time.perf_counter() - t0
        stats.c["candidate_list_builds"] += 1
        key = (tuple(start), tuple(goal))
        if key in stats.built_this_window:
            stats.c["candidate_list_rebuilds"] += 1
        stats.built_this_window.add(key)
        stats.c["candidate_paths_generated"] += len(r)
        return r

    def check_path_collision(path, agent_id, start_pos, reservations, temp_reservations=None, curr_map_layout=None):
        stats.c["collision_checks_total"] += 1
        if stats.ctx == "fbp":
            stats.c["candidate_evals" if temp_reservations is not None else "bump_checks"] += 1
        elif stats.ctx == "restore":
            stats.c["restore_checks"] += 1
        return orig_check(path, agent_id, start_pos, reservations, temp_reservations, curr_map_layout)

    def find_best_path(cur_agent, cur_start_loc, priority_rank, cur_rank, agent_counters,
                       max_replans, safe_paths, agent_paths, reservations,
                       safe_reservations, curr_map_layout, max_bump_agents, find_path_strat,
                       allow_replan_l2h, visited_agents):
        stats.c["fbp_calls"] += 1
        stats.c["agent_iterations"] += 1  # find_best_path is called exactly once per queue-front iteration
        stats.planned_snapshot = agent_paths
        prev, stats.ctx = stats.ctx, "fbp"
        t0 = time.perf_counter()
        try:
            r = orig_fbp(cur_agent, cur_start_loc, priority_rank, cur_rank, agent_counters,
                         max_replans, safe_paths, agent_paths, reservations,
                         safe_reservations, curr_map_layout, max_bump_agents, find_path_strat,
                         allow_replan_l2h, visited_agents)
        finally:
            stats.ctx = prev
            stats.t["t_find_best_path"] += time.perf_counter() - t0
        if r is None:
            stats.c["fbp_failures"] += 1
            # Same predicate as winPIBTPro uses to choose the branch.
            if agent_counters[cur_agent.agent_id] < max_replans and allow_replan_l2h:
                stats.c["replan_requests"] += 1
            else:
                stats.c["fallbacks"] += 1
        return r

    def clear_subtree(self, agent_paths, agent, root_nodes, reservations, priority_rank, visited_agents):
        stats.c["clear_subtree_calls"] += 1
        stats.planned_snapshot = agent_paths
        t0 = time.perf_counter()
        try:
            return orig_clear(self, agent_paths, agent, root_nodes, reservations, priority_rank, visited_agents)
        finally:
            stats.t["t_clear_subtree"] += time.perf_counter() - t0

    def clear_subtree_recursive(self, agent_paths, agent, root_nodes, reservations, affected_agents=None):
        # NB: callers always pass affected_agents explicitly; the default is never used.
        stats.c["cleanup_node_ops"] += 1
        if affected_agents:  # non-empty => this node is a descendant, not the clear root
            stats.c["invalidated_agents"] += 1
            if agent.agent_id in agent_paths:
                stats.c["invalidated_planned"] += 1
        return orig_clear_rec(self, agent_paths, agent, root_nodes, reservations, affected_agents)

    def add_soft_dependencies(self, affected_agents):
        stats.c["soft_to_hard_conversions"] += sum(len(a.soft_parents) for a in affected_agents)
        return orig_soft(self, affected_agents)

    def winPIBTPro(*a, **k):
        stats.window_idx += 1
        stats.c["windows"] += 1
        stats.built_this_window = set()
        t0 = time.perf_counter()
        r = M._inner_winPIBTPro(*a, **k)
        stats.t["t_winPIBTPro"] += time.perf_counter() - t0
        stats.c["forced_wait_agent_windows"] += len(r[1])
        return r

    def simulate(*a, **k):
        t0 = time.perf_counter()
        r = orig_sim(*a, **k)
        stats.t["t_simulate"] += time.perf_counter() - t0
        stats.result = r
        return r

    M._inner_winPIBTPro = orig_win
    M.enumerate_all_paths_window = enumerate_all_paths_window
    M.check_path_collision = check_path_collision
    M.find_best_path = find_best_path
    M.winPIBTPro = winPIBTPro
    M.simulate = simulate
    AQ.clear_subtree = clear_subtree
    AQ.clear_subtree_recursive = clear_subtree_recursive
    AQ.add_soft_dependencies = add_soft_dependencies
    return stats


def set_inner_winPIBTPro(M, fn):
    """Replace the planner called inside the instrumented winPIBTPro wrapper."""
    M._inner_winPIBTPro = fn

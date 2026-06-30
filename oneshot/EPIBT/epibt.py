"""Run the EPIBT baseline solver on one map/scenario instance.

EPIBT keeps an inherited rolling path for every agent, then lets higher-priority
agents recursively push lower/equal-priority agents within a bounded revisit
limit. The script writes one CSV row for the requested run.
"""

import os
import argparse
import numpy as np
import csv
from collections import defaultdict, deque
from tqdm import tqdm
import time
import itertools
import random
import pdb


def get_sorted_operations(agent_idx, start_loc, goal_loc, window_size, grid_map, bd):
    """
    Performs BFS to find all valid paths of length 'window_size'.
    Returns a list of operations sorted by:
    1. Final Distance to Goal (Ascending)
    2. Leaves Goal Penalty (If at goal, penalize ANY deviation from the goal tile)
    3. Random Tie-break
    """
    heuristic_map = bd[agent_idx]
    H, W = grid_map.shape
    start_pos = tuple(start_loc)
    goal_pos = tuple(goal_loc)

    directions = [(0, 1), (1, 0), (-1, 0), (0, -1), (0,0)]

    queue = deque([(start_pos, [start_pos])])

    found_paths = []
    max_paths = 625  # Limit search width for performance

    while queue and len(found_paths) < max_paths:
        current_pos, path = queue.popleft()

        if len(path) == window_size + 1:
            found_paths.append(path)
            continue

        for dr, dc in directions:
            next_r, next_c = current_pos[0] + dr, current_pos[1] + dc

            if not (0 <= next_r < H and 0 <= next_c < W):
                continue

            if grid_map[next_r, next_c] == 1:
                continue

            queue.append(((next_r, next_c), path + [(next_r, next_c)]))

    def get_path_score(path_tuple):
        final_node = path_tuple[-1]
        final_dist = heuristic_map[final_node[0], final_node[1]]
        if final_dist == -1: final_dist = float('inf')

        leaves_goal_penalty = 0
        if start_pos == goal_pos:
            for loc in path_tuple:
                if loc != goal_pos:
                    leaves_goal_penalty = 1
                    break

        return (final_dist, leaves_goal_penalty, random.random())

    found_paths.sort(key=get_path_score)

    operations = [p[1:] for p in found_paths]

    return operations


def parse_map_file(map_file):
    with open(map_file, 'r') as f:
        lines = f.readlines()
    map_lines = []
    reading_map = False
    for line in lines:
        line = line.strip()
        if line.startswith('map'):
            reading_map = True
            continue
        if reading_map and line:
            map_lines.append(line)
    height = len(map_lines)
    width = len(map_lines[0])
    grid_map = np.zeros((height, width), dtype=int)
    for i, line in enumerate(map_lines):
        for j, char in enumerate(line):
            if char in ['@', 'O', 'T', 'W']:
                grid_map[i, j] = 1
            else:
                grid_map[i, j] = 0
    return grid_map

def parse_scene(scen_file):
    """Parse MovingAI start/goal rows into row,col coordinates."""
    start_locations = []
    goal_locations = []
    with open(scen_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('version') or not line:
                continue
            tokens = line.split('\t')
            if len(tokens) >= 9:
                # MovingAI stores x,y, but the solver uses row,col indexing.
                start_locations.append((int(tokens[5]), int(tokens[4])))
                goal_locations.append((int(tokens[7]), int(tokens[6])))
    return np.array(start_locations, dtype=int), np.array(goal_locations, dtype=int)

def compute_distances_bfs(grid_map, goal_pos):
    """Compute a goal-distance heuristic table for one agent."""
    H, W = grid_map.shape
    distances = np.full((H, W), -1, dtype=int)
    if grid_map[goal_pos[0], goal_pos[1]] == 1:
        return distances
    queue = deque([(goal_pos[0], goal_pos[1], 0)])
    distances[goal_pos[0], goal_pos[1]] = 0
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    while queue:
        r, c, dist = queue.popleft()
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and grid_map[nr, nc] == 0 and distances[nr, nc] == -1:
                distances[nr, nc] = dist + 1
                queue.append((nr, nc, dist + 1))
    return distances

def getCosts(solution_path, goal_locs):
    """Return flowtime, non-resting cost, final goal count, and makespan."""
    if len(solution_path) == 0: return 0, 0, 0, 0
    at_goal = np.all(np.equal(solution_path, np.expand_dims(goal_locs, 0)), axis=2)
    not_at_goal = 1 - at_goal
    last_timestep_at_goal = len(at_goal) - np.argmax(not_at_goal[::-1], axis=0)
    last_timestep_at_goal = np.minimum(last_timestep_at_goal, len(at_goal)-1)
    total_cost_true = last_timestep_at_goal.sum()
    resting_at_goal = np.logical_and(at_goal[:-1], at_goal[1:])
    total_cost_not_resting = (1 - resting_at_goal).sum()
    num_agents_at_goal = np.sum(at_goal[-1])
    makespan = np.max(last_timestep_at_goal) if len(last_timestep_at_goal) > 0 else 0
    return total_cost_true, total_cost_not_resting, num_agents_at_goal, makespan

def verify_solution(solution_path, grid_map):
    if len(solution_path) == 0: return True, "Empty path"
    T, N, _ = solution_path.shape

    for t in range(T):
        current_pos = solution_path[t]

        pos_t_map = {}

        for i in range(N):
            r, c = current_pos[i]
            loc_tuple = (r, c)

            if not (0 <= r < grid_map.shape[0] and 0 <= c < grid_map.shape[1]):
                return False, f"OOB: Agent {i} at {loc_tuple} at t={t}"

            if grid_map[r, c] == 1:
                return False, f"Obstacle: Agent {i} hit static obstacle at {loc_tuple} at t={t}"

            if loc_tuple in pos_t_map:
                conflict_agent = pos_t_map[loc_tuple]
                return False, f"Vertex Collision: Agent {i} and Agent {conflict_agent} both at {loc_tuple} at t={t}"

            pos_t_map[loc_tuple] = i

        if t < T - 1:
            next_pos = solution_path[t+1]
            for i in range(N):
                u = tuple(current_pos[i])      # Agent i current
                v = tuple(next_pos[i])         # Agent i next

                # If agent stays still, no swap possible
                if u == v: continue

                # Check if another agent j was at v at time t
                if v in pos_t_map:
                    j = pos_t_map[v]

                    # Check if agent j is moving to u at time t+1
                    if tuple(next_pos[j]) == u:
                        return False, f"Swap Conflict: Agent {i} ({u}->{v}) and Agent {j} ({v}->{u}) at t={t}->{t+1}"

    return True, "Valid"

def compute_wait_usage(solution_path, goal_locs):
    """
    Calculates proportion of non-goal wait actions.
    Metric = (Count of Waits NOT at Goal) / (NumAgents * (NumTimesteps - 1))
    """
    if solution_path.shape[0] <= 1:
        return 0.0

    T, N, _ = solution_path.shape

    current_pos = solution_path[1:]
    prev_pos = solution_path[:-1]

    is_waiting = np.all(current_pos == prev_pos, axis=2)

    goals_expanded = np.expand_dims(goal_locs, 0)
    is_at_goal = np.all(current_pos == goals_expanded, axis=2)

    relevant_waits = np.logical_and(is_waiting, ~is_at_goal)

    total_non_goal_waits = np.sum(relevant_waits)

    total_actions = N * (T - 1)

    if total_actions == 0:
        return 0.0

    return total_non_goal_waits / total_actions


def updatePriorities(prev_priorities, at_goal, epsilons):
    agent_priorities = prev_priorities.copy()

    # (Active agents are always > 1, so this won't conflict with the logic below)
    agent_priorities[~at_goal] += 1

    # If you are at goal but your priority is high (> 1), you just arrived.
    mask_arriving = at_goal & (prev_priorities > 1)
    agent_priorities[mask_arriving] = epsilons[mask_arriving]

    # If you are at goal and priority is low (< 1), you have been there for at least one turn.
    # Logic: 0.45 -> -0.55 -> -1.55 ...
    mask_staying = at_goal & (prev_priorities < 1)
    agent_priorities[mask_staying] -= 1

    return agent_priorities


def check_collisions_v2(path, agent_id, start_loc, reservations, curr_map_layout):
    """
    Returns the ID of the agent colliding with 'path'.
    Returns -1 if free, -2 if multi-collision (invalid).
    Matches C++ get_used() logic.
    """
    colliding_agents = set()
    prev = tuple(start_loc)

    for t, nxt in enumerate(path):
        abs_t = t + 1
        nxt_tuple = (nxt[0], nxt[1])

        if (abs_t, nxt[0], nxt[1]) in reservations:
            collider = reservations[(abs_t, nxt[0], nxt[1])]
            colliding_agents.add(collider)

        res_agent = reservations.get((abs_t, prev[0], prev[1]))
        if res_agent is not None and res_agent != agent_id:
            # Check if that agent came from my target (Swap)
            is_swap = False
            if abs_t == 1:
                if curr_map_layout[nxt[0], nxt[1]] == res_agent:
                    is_swap = True
            else:
                if reservations.get((abs_t - 1, nxt[0], nxt[1])) == res_agent:
                    is_swap = True

            if is_swap:
                colliding_agents.add(res_agent)

        prev = nxt_tuple

    if len(colliding_agents) == 0:
        return -1
    if len(colliding_agents) > 1:
        return -2 # Invalid, multiple collisions
    return list(colliding_agents)[0]

def update_reservations(reservations, agent_id, path, remove=False):
    """Add or remove an agent's current window path from the reservation table."""
    for t, loc in enumerate(path):
        key = (t + 1, loc[0], loc[1])
        if remove:
            if reservations.get(key) == agent_id:
                del reservations[key]
        else:
            reservations[key] = agent_id

def epibt_recursive(k, p, grid_map, bd, current_locs, goal_locs,
                    reservations, planned_paths, inherited_paths,
                    visited, hit,
                    revisit_limit, window_size,
                    start_time, time_limit, curr_map_layout, priorities):
    """Try to plan agent k, recursively pushing one colliding agent at a time."""

    if time.time() - start_time > time_limit: return False

    hit[k] = 1 # Cycle detection in current recursion branch

    # Candidates are full window paths ordered by final heuristic distance.
    sorted_paths = get_sorted_operations(k, current_locs[k], goal_locs[k], window_size, grid_map, bd)

    for i, op in enumerate(sorted_paths):
        # Check conflicts
        collider = check_collisions_v2(op, k, current_locs[k], reservations, curr_map_layout)

        if collider == -1:
            update_reservations(reservations, k, op, remove=False)
            planned_paths[k] = op
            hit[k] = 0
            visited[k] += 1
            return True

        if collider == -2:
            continue

        l = collider

        p_l = priorities[l]

        # Only push agents that are not already in this recursion branch, have not
        # exceeded the revisit limit, and do not outrank the original caller.
        if hit[l] == 1 or visited[l] >= revisit_limit or p_l > p:
            continue

        prev_path_l = planned_paths[l]
        update_reservations(reservations, l, prev_path_l, remove=True)

        # Add k's path
        update_reservations(reservations, k, op, remove=False)
        planned_paths[k] = op

        # Recurse on l
        if epibt_recursive(l, p, grid_map, bd, current_locs, goal_locs,
                           reservations, planned_paths, inherited_paths,
                           visited, hit, revisit_limit, window_size,
                           start_time, time_limit, curr_map_layout, priorities):
            hit[k] = 0
            visited[k] += 1
            return True

        # Backtrack: remove k's failed path and restore the collider's old path.
        update_reservations(reservations, k, op, remove=True)
        update_reservations(reservations, l, prev_path_l, remove=False)
        planned_paths[l] = prev_path_l

    hit[k] = 0
    visited[k] += 1
    return False

def simulate(grid_map, bd, start_locations, goal_locations, max_steps, args):
    """Run EPIBT one committed step at a time until success, timeout, or step cap."""
    num_agents = len(start_locations)
    cur_locs = start_locations.copy()

    # Epsilons make priority ties deterministic under the configured random seed.
    agent_epsilons = np.random.rand(num_agents)

    # Start with distance-to-go so farther agents receive higher initial priority.
    base_priorities = np.array([bd[i, start_locations[i,0], start_locations[i,1]]
                           for i in range(num_agents)], dtype=float)

    # Add random epsilon to each priority (different for each agent) between 0 and 1
    # so that this acts as the random tiebreaker automatically.
    priorities = base_priorities + agent_epsilons

    solution_path = [cur_locs.copy()]

    # Inherited paths are the previous window shifted left; initially every agent waits.
    prev_paths = {}
    for i in range(num_agents):
        prev_paths[i] = [tuple(cur_locs[i])] * args.window_size

    start_time = time.time()
    success = False

    max_revisit_overflow_count = 0
    max_revisit_overflow_prop = 0.0

    # Pre-allocate agent ID array for lexsort
    agent_ids = np.arange(num_agents)

    for step in tqdm(range(max_steps)):
        if time.time() - start_time > args.timeLimit: break

        at_goal = np.array([cur_locs[i][0]==goal_locations[i][0] and cur_locs[i][1]==goal_locations[i][1]
                             for i in range(num_agents)])

        # Calculate denominator (Agents NOT at goal)
        num_active_agents = num_agents - np.sum(at_goal)

        if np.all(at_goal):
            success = True
            break

        priorities = updatePriorities(priorities, at_goal, agent_epsilons)

        # Sort by Priority (Descending) then ID (Ascending)
        agent_order = np.lexsort((agent_ids, -priorities))

        reservations = {}
        visited = np.zeros(num_agents, dtype=int)
        hit = np.zeros(num_agents, dtype=int)

        # Map layout for collision checks at t=1
        curr_map_layout = np.full(grid_map.shape, -1, dtype=int)
        for i in range(num_agents):
            r, c = cur_locs[i]
            curr_map_layout[r, c] = i

        # Inheritance keeps the previously planned suffix collision-free by default.
        inherited_paths = [None] * num_agents

        # Calculate Inherited Paths first
        for k in range(num_agents):
            old_path = prev_paths[k]
            new_inherited = old_path[1:] + [old_path[-1]]
            inherited_paths[k] = new_inherited

        planned_paths = list(inherited_paths)

        # Pre-reserve inherited paths so replanning agents must respect everyone else.
        for k in range(num_agents):
            update_reservations(reservations, k, inherited_paths[k], remove=False)

        for k in agent_order:
            if visited[k] > 0: continue

            # Remove only this agent's inherited path while it searches alternatives.
            current_plan = planned_paths[k]
            update_reservations(reservations, k, current_plan, remove=True)

            # Attempt to find a path
            success_build = epibt_recursive(k, priorities[k], grid_map, bd, cur_locs, goal_locations,
                                            reservations, planned_paths, inherited_paths,
                                            visited, hit, args.revisitLimit, args.window_size,
                                            start_time, args.timeLimit, curr_map_layout, priorities)

            # If search failed, keep the inherited path as a safe fallback.
            if not success_build:
                planned_paths[k] = inherited_paths[k]
                update_reservations(reservations, k, inherited_paths[k], remove=False)

        # Revisit-limit stats count active agents that hit the recursion cap this step.
        step_revisit_overflow_count = 0

        for k in range(num_agents):
            # If agent is already at goal, skip
            if at_goal[k]:
                continue

            # Check the visited array which tracks recursion calls
            if visited[k] >= args.revisitLimit:
                step_revisit_overflow_count += 1

        if step_revisit_overflow_count > max_revisit_overflow_count:
            max_revisit_overflow_count = step_revisit_overflow_count

        if num_active_agents > 0:
            current_prop = step_revisit_overflow_count / num_active_agents
        else:
            current_prop = 0.0

        if current_prop > max_revisit_overflow_prop:
            max_revisit_overflow_prop = current_prop

        # EPIBT commits only the first move from each planned window.
        next_locs = cur_locs.copy()
        for k in range(num_agents):
            final_path = planned_paths[k]

            # Safety fallback
            if final_path is None:
                final_path = [tuple(cur_locs[k])] * args.window_size

            next_locs[k] = np.array(final_path[0])
            prev_paths[k] = final_path

        cur_locs = next_locs
        solution_path.append(cur_locs.copy())

    solution_path = np.array(solution_path)
    cost, cost_nr, goal_cnt, makespan = getCosts(solution_path, goal_locations)

    return solution_path, cost, makespan, goal_cnt, success, max_revisit_overflow_count, max_revisit_overflow_prop

def main(args):
    """Load inputs, compute heuristics, run EPIBT, and append CSV output."""
    np.random.seed(args.seed)
    random.seed(args.seed)
    grid_map = parse_map_file(args.mapFile)
    start_locs, goal_locs = parse_scene(args.scenFile)

    start_locs = start_locs[:args.agentNum]
    goal_locs = goal_locs[:args.agentNum]

    print("Computing BFS distances on the fly...")
    # Unlike MDPIBT.py, this baseline computes per-run heuristics directly.
    bd_list = []
    for i in range(args.agentNum):
        bd_list.append(compute_distances_bfs(grid_map, goal_locs[i]))
    bd = np.array(bd_list)

    if args.maxSteps.endswith('x'):
        # "2x" means a multiplier of the longest valid single-agent shortest path.
        valid_dists = [bd[i, start_locs[i,0], start_locs[i,1]] for i in range(args.agentNum)]
        valid_dists = [d for d in valid_dists if d != -1]

        longest = max(valid_dists) if valid_dists else 0
        multiplier = int(args.maxSteps[:-1])
        max_steps = multiplier * longest if longest > 0 else multiplier * 200
    else:
        max_steps = int(args.maxSteps)

    print(f"EPIBT: Agents={args.agentNum}, Window={args.window_size}, RevisitLimit={args.revisitLimit}")

    start_t = time.time()

    path, cost, makespan, at_goal, success, max_revisit_overflow_count, max_revisit_overflow_prop = simulate(
        grid_map, bd, start_locs, goal_locs, max_steps, args
    )
    runtime = time.time() - start_t

    avg_wait_prop = compute_wait_usage(path, goal_locs)

    valid, msg = verify_solution(path, grid_map)
    print(f"Result: Success={success}, Valid={valid} ({msg})")
    print(f"Agents at Goal: {at_goal} / {args.agentNum}")
    print(f"Cost: {cost}, Makespan: {makespan}, Runtime: {runtime:.4f}s")
    print(f"Max Revisit Overflow: {max_revisit_overflow_count} ({max_revisit_overflow_prop:.2%})")
    print(f"Avg Wait Prop (Non-Goal): {avg_wait_prop:.4f}")

    output_dir = os.path.dirname(args.outputCSVFile)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Append-only logging lets the batch runner resume from partially completed CSVs.
    file_exists = os.path.isfile(args.outputCSVFile)
    with open(args.outputCSVFile, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['mapFile','scenFile','agentNum','seed','window_size','revisitLimit',
                             'success','valid','agents_at_goal','cost','makespan','runtime',
                             'max_revisit_overflow_count', 'max_revisit_overflow_prop', 'avg_wait_prop'])

        writer.writerow([args.mapFile, args.scenFile, args.agentNum, args.seed, args.window_size, args.revisitLimit,
                         success, valid, at_goal, cost, makespan, runtime,
                         max_revisit_overflow_count, max_revisit_overflow_prop, avg_wait_prop])

    if args.outputPathsFile:
        np.save(args.outputPathsFile, path)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mapFile', type=str, required=True)
    parser.add_argument('--scenFile', type=str, required=True)
    parser.add_argument('--agentNum', type=int, required=True)
    parser.add_argument('--maxSteps', type=str, default="2x")
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--timeLimit', type=int, default=600)
    parser.add_argument('--outputCSVFile', type=str, required=True)
    parser.add_argument('--outputPathsFile', type=str, default=None)

    parser.add_argument('--window_size', type=int, default=3)
    parser.add_argument('--revisitLimit', type=int, default=100)

    args = parser.parse_args()
    main(args)

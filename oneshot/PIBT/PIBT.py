"""Run the PIBT baseline solver on one MovingAI-style map/scenario pair.

The script loads a map and scenario file, precomputes goal-distance heuristics,
simulates PIBT until success or timeout, and appends one result row to CSV.
"""

import os
import argparse
import numpy as np
import csv
from collections import defaultdict, deque
from tqdm import tqdm
import time


def parse_map_file(map_file):
    """Parse a MovingAI .map file into a 0/1 obstacle grid."""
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
                grid_map[i, j] = 1 # Obstacle
            else:
                grid_map[i, j] = 0 # Free

    return grid_map

def parse_scene(scen_file):
    """Read start and goal coordinates from a MovingAI .scen file."""
    start_locations = []
    goal_locations = []
    with open(scen_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('version') or not line:
                continue
            tokens = line.split('\t')
            if len(tokens) >= 9:
                # MovingAI scenarios store x,y; the solver uses row,col indexing.
                start_locations.append((int(tokens[5]), int(tokens[4])))
                goal_locations.append((int(tokens[7]), int(tokens[6])))
    return np.array(start_locations, dtype=int), np.array(goal_locations, dtype=int)

def compute_distances_bfs(grid_map, goal_pos):
    """Compute shortest-path distances from every free cell to one goal."""
    H, W = grid_map.shape
    distances = np.full((H, W), -1, dtype=int)

    if grid_map[goal_pos[0], goal_pos[1]] == 1:
        return distances

    queue = deque([(goal_pos[0], goal_pos[1], 0)])
    distances[goal_pos[0], goal_pos[1]] = 0

    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    # Search outward from the goal so each agent can greedily query its distance-to-go.
    while queue:
        r, c, dist = queue.popleft()
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and grid_map[nr, nc] == 0 and distances[nr, nc] == -1:
                distances[nr, nc] = dist + 1
                queue.append((nr, nc, dist + 1))
    return distances

def getCosts(solution_path, goal_locs):
    """Return total cost, non-resting cost, completed agents, and makespan."""
    if len(solution_path) == 0:
        return 0, 0, 0, 0

    at_goal = np.all(np.equal(solution_path, np.expand_dims(goal_locs, 0)), axis=2)
    not_at_goal = 1 - at_goal

    # Find the final timestep at which each agent was still not at its goal.
    last_timestep_at_goal = len(at_goal) - np.argmax(not_at_goal[::-1], axis=0)
    last_timestep_at_goal = np.minimum(last_timestep_at_goal, len(at_goal)-1)
    total_cost_true = last_timestep_at_goal.sum()

    # The alternate cost metric does not charge agents for waiting after arrival.
    resting_at_goal = np.logical_and(at_goal[:-1], at_goal[1:])
    total_cost_not_resting = (1 - resting_at_goal).sum()
    num_agents_at_goal = np.sum(at_goal[-1])

    if len(last_timestep_at_goal) > 0:
        makespan = np.max(last_timestep_at_goal)
    else:
        makespan = 0

    return total_cost_true, total_cost_not_resting, num_agents_at_goal, makespan

def compute_wait_usage(solution_path, goal_locs):
    """Calculate the proportion of timesteps where active agents wait in place."""
    if len(solution_path) <= 1: return 0.0
    T, N, _ = solution_path.shape

    current_pos = solution_path[1:]
    prev_pos = solution_path[:-1]

    is_waiting = np.all(current_pos == prev_pos, axis=2)

    goals_expanded = np.expand_dims(goal_locs, 0)
    is_at_goal = np.all(current_pos == goals_expanded, axis=2)

    relevant_waits = np.logical_and(is_waiting, ~is_at_goal)

    total_non_goal_waits = np.sum(relevant_waits)
    total_actions = N * (T - 1)

    if total_actions == 0: return 0.0
    return total_non_goal_waits / total_actions

def verify_solution(solution_path, grid_map):
    """Validate bounds, obstacle, vertex-collision, and edge-swap constraints."""
    if len(solution_path) == 0:
        return True, "Empty path"

    T, N, _ = solution_path.shape
    for t in range(T):
        current_pos = solution_path[t]
        locs_tuples = [tuple(loc) for loc in current_pos]
        if len(set(locs_tuples)) != N:
            return False, f"Vertex collision detected at timestep {t}"

        for i in range(N):
            r, c = current_pos[i]
            if not (0 <= r < grid_map.shape[0] and 0 <= c < grid_map.shape[1]):
                return False, f"Agent {i} out of bounds at timestep {t}"
            if grid_map[r, c] == 1:
                return False, f"Agent {i} on obstacle at timestep {t} ({r},{c})"

        if t < T - 1:
            next_pos = solution_path[t+1]
            pos_t_map = {tuple(current_pos[i]): i for i in range(N)}
            for i in range(N):
                u = tuple(current_pos[i])
                v = tuple(next_pos[i])
                if u == v: continue
                # Edge conflicts are two agents swapping positions in one timestep.
                if v in pos_t_map:
                    j = pos_t_map[v]
                    if tuple(next_pos[j]) == u:
                        return False, f"Swap conflict detected at timestep {t} between agents {i} and {j}"

    return True, "Valid"


LABEL_TO_MOVES = np.array([[0,0], [0,1], [1,0], [-1,0], [0,-1]])

def get_bd_prefs(locs, bd, range_num_agents):
    """Rank wait/move actions by heuristic distance, occupancy, and random tie-breaks."""
    action_preferences = np.zeros((len(locs), 5), dtype=int)
    occupied_pos = set(map(tuple, locs))

    for i in range_num_agents:
        cur_loc = locs[i]
        candidates = []
        for j, move in enumerate(LABEL_TO_MOVES):
            next_loc = cur_loc + move
            if 0 <= next_loc[0] < bd.shape[1] and 0 <= next_loc[1] < bd.shape[2]:
                dist = bd[i, next_loc[0], next_loc[1]]
                if dist == -1: dist = float('inf')
            else:
                dist = float('inf')

            # Sorting favors shorter paths, then currently unoccupied cells, then randomness.
            is_occupied = 1 if tuple(next_loc) in occupied_pos else 0
            noise = np.random.random()
            candidates.append((dist, is_occupied, noise, j))

        candidates.sort()
        for rank, (_, _, _, action_idx) in enumerate(candidates):
            action_preferences[i, rank] = action_idx

    return action_preferences

def updatePriorities(prev_priorities, at_goal):
    """Raise active-agent priorities and demote agents already resting at goals."""
    agent_priorities = prev_priorities.copy()
    # Parked agents become increasingly low priority so active agents can displace them.
    agent_priorities[(prev_priorities <= 0) & at_goal] -= 1
    agent_priorities[(prev_priorities > 0) & at_goal] = 0
    # Agents still en route gain priority over time to reduce starvation.
    agent_priorities[~at_goal] = np.maximum(prev_priorities[~at_goal], 0) + 1
    return agent_priorities

def pibtRecursive(grid_map, agent_id, action_preferences, planned_agents, move_matrix,
         occupied_nodes, occupied_edges, current_locs, current_locs_to_agent,
         start_time, timeLimit):
    """Try to reserve one agent's move, recursively resolving occupied targets."""
    moves_ordered = LABEL_TO_MOVES[action_preferences[agent_id]]
    if time.time() - start_time > timeLimit: return False
    current_pos = current_locs[agent_id]

    for aMove in moves_ordered:
        next_loc = current_pos + aMove
        # Reserve only legal next-step cells and reject already reserved reverse edges.
        if not (0 <= next_loc[0] < grid_map.shape[0] and 0 <= next_loc[1] < grid_map.shape[1]): continue
        if grid_map[next_loc[0], next_loc[1]] == 1: continue
        if occupied_nodes[next_loc[0], next_loc[1]]: continue
        rev_edge_key = tuple([*next_loc, *current_pos])
        if rev_edge_key in occupied_edges and occupied_edges[rev_edge_key]: continue

        move_matrix[agent_id] = aMove
        planned_agents[agent_id] = True
        occupied_nodes[next_loc[0], next_loc[1]] = True
        edge_key = tuple([*current_pos, *next_loc])
        occupied_edges[edge_key] = True

        conflicting_agent = current_locs_to_agent[next_loc[0], next_loc[1]]
        if conflicting_agent != -1 and conflicting_agent != agent_id:
            # Priority inheritance: ask the blocking agent to plan next.
            if planned_agents[conflicting_agent]: return True
            isvalid = pibtRecursive(grid_map, conflicting_agent, action_preferences, planned_agents,
                                    move_matrix, occupied_nodes, occupied_edges, current_locs,
                                    current_locs_to_agent, start_time, timeLimit)
            if isvalid: return True
            else:
                # Backtrack this reservation and try the next preferred move.
                planned_agents[agent_id] = False
                occupied_nodes[next_loc[0], next_loc[1]] = False
                occupied_edges[edge_key] = False
                continue
        else:
            return True
    return False

def pibt(grid_map, action_preferences, current_locs, agent_priorities, start_time, timeLimit):
    """Plan one simultaneous PIBT timestep in descending priority order."""
    agent_order = np.argsort(-agent_priorities)
    move_matrix = np.zeros((len(agent_priorities), 2), dtype=int)
    occupied_nodes = np.zeros(grid_map.shape, dtype=bool)
    occupied_edges = defaultdict(bool)
    planned_agents = np.zeros(len(agent_priorities), dtype=bool)
    current_locs_to_agent = np.full(grid_map.shape, -1, dtype=int)
    # This lookup identifies who currently occupies a target cell during recursion.
    current_locs_to_agent[current_locs[:,0], current_locs[:,1]] = np.arange(len(current_locs))

    for agent_id in agent_order:
        if planned_agents[agent_id]: continue
        pibt_worked = pibtRecursive(grid_map, agent_id, action_preferences, planned_agents,
                            move_matrix, occupied_nodes, occupied_edges,
                            current_locs, current_locs_to_agent, start_time, timeLimit)
        if not pibt_worked: return move_matrix, False
    return move_matrix, True


def simulate(grid_map, bd, start_locations, goal_locations, max_steps, args):
    """Execute PIBT until all agents reach goals, the step cap, or the timeout."""
    cur_locs = start_locations.copy()
    num_agents = len(start_locations)
    range_num_agents = np.arange(num_agents)
    # Initialize priorities from distance-to-go; updatePriorities then evolves them over time.
    agent_priorities = bd[range(num_agents), start_locations[:,0], start_locations[:,1]].astype(float)
    if agent_priorities.max() > 0: agent_priorities = agent_priorities / agent_priorities.max()
    solution_path = [cur_locs.copy()]
    success = False
    start_time = time.time()
    pbar = tqdm(total=max_steps)

    for step in range(max_steps):
        pbar.update(1)
        agents_at_goal = np.all(np.equal(cur_locs, goal_locations), axis=1)

        if np.all(agents_at_goal):
            success = True
            break

        # Preferences depend on the current positions, so refresh priorities first.
        agent_priorities = updatePriorities(agent_priorities, agents_at_goal)
        if time.time() - start_time > args.timeLimit:
            print("Time limit hit")
            break

        # Preferences are recomputed after every simultaneous move.
        action_preferences = get_bd_prefs(cur_locs, bd, range_num_agents)
        new_move, pibt_worked = pibt(grid_map, action_preferences, cur_locs, agent_priorities, start_time, args.timeLimit)

        if not pibt_worked:
            print("PIBT Failed to find solution at step {}".format(step))
            break

        cur_locs = cur_locs + new_move
        solution_path.append(cur_locs.copy())

    pbar.close()
    solution_path = np.array(solution_path)
    total_cost_true, total_cost_not, num_at_goal, makespan = getCosts(solution_path, goal_locations)

    return solution_path, total_cost_true, total_cost_not, num_at_goal, success, makespan

def main(args):
    """Load inputs, run PIBT, and write the requested CSV/path outputs."""
    np.random.seed(args.seed)
    if not os.path.exists(args.mapFile): raise FileNotFoundError(f'Map file: {args.mapFile} not found.')
    grid_map = parse_map_file(args.mapFile)
    if not os.path.exists(args.scenFile): raise FileNotFoundError(f'Scen file: {args.scenFile} not found.')
    start_locations, goal_locations = parse_scene(args.scenFile)
    num_agents = args.agentNum
    if len(start_locations) < num_agents: raise ValueError("Not enough agents in scen file")
    # Batch experiments use the first N rows of each scenario for each agent count.
    start_locations = start_locations[:num_agents]
    goal_locations = goal_locations[:num_agents]

    map_name = os.path.splitext(os.path.basename(args.mapFile))[0]
    heuristic_dir = 'heuristics'
    os.makedirs(heuristic_dir, exist_ok=True)
    heuristic_file = os.path.join(heuristic_dir, f'{map_name}_heuristics.npz')

    # Cache one BFS distance table per unique goal cell for repeat experiments.
    heuristic_db = {}
    if os.path.exists(heuristic_file):
        print(f"Loading heuristic database: {heuristic_file}")
        try:
            with np.load(heuristic_file, allow_pickle=True) as data:
                heuristic_db = {key: data[key] for key in data.files}
        except Exception:
            heuristic_db = {}

    distances_all_agents = []
    db_updated = False
    for i in range(num_agents):
        goal_r, goal_c = goal_locations[i]
        db_key = f"{goal_r}_{goal_c}"
        # Multiple agents can share a goal cell across runs, so cache by goal coordinate.
        if db_key in heuristic_db:
            distances_all_agents.append(heuristic_db[db_key])
        else:
            distances = compute_distances_bfs(grid_map, (goal_r, goal_c))
            heuristic_db[db_key] = distances
            distances_all_agents.append(distances)
            db_updated = True

    if db_updated:
        try: np.savez_compressed(heuristic_file, **heuristic_db)
        except Exception: pass

    bd = np.array(distances_all_agents)

    if args.maxSteps.endswith('x'):
        # "2x" means a multiplier of the longest single-agent shortest path.
        longest_dist = np.max(bd)
        max_steps = int(args.maxSteps[:-1]) * longest_dist if longest_dist > 0 else int(args.maxSteps[:-1])*100
    else:
        max_steps = int(args.maxSteps)

    print(f"Running {args.agentNum} agents on {args.mapFile} for max {max_steps} steps.")
    runtime_start = time.time()

    solution, cost, cost_nr, num_at_goal, success, makespan = simulate(
        grid_map, bd, start_locations, goal_locations, max_steps, args)

    total_time = time.time() - runtime_start

    is_valid, msg = verify_solution(solution, grid_map)
    avg_wait_prop = compute_wait_usage(solution, goal_locations)

    print(f"Success: {success}, Valid: {is_valid} ({msg}), Cost: {cost}, Makespan: {makespan}, Agents@Goal: {num_at_goal}/{num_agents}, Time: {total_time:.4f}s")
    print(f"Avg Traffic Wait Prop: {avg_wait_prop:.4f}")

    # Create the CSV header once, then append one row per run.
    if not os.path.exists(args.outputCSVFile):
        os.makedirs(os.path.dirname(args.outputCSVFile), exist_ok=True)
        with open(args.outputCSVFile, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['mapFile', 'scenFile', 'agentNum', 'seed', 'maxSteps',
                             'success', 'is_valid', 'total_cost', 'makespan',
                             'num_agents_at_goal', 'runtime', 'avg_wait_prop'])

    with open(args.outputCSVFile, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([args.mapFile, args.scenFile, args.agentNum, args.seed, args.maxSteps,
                         success, is_valid, cost, makespan,
                         num_at_goal, total_time, avg_wait_prop])

    if args.outputPathsFile:
        np.save(args.outputPathsFile, solution)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mapFile', type=str, required=True, help="Path to .map file")
    parser.add_argument('--scenFile', type=str, required=True, help="Path to .scen file")
    parser.add_argument('--agentNum', type=int, required=True)
    parser.add_argument('--maxSteps', type=str, default="2x")
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--timeLimit', type=int, default=600)
    parser.add_argument('--outputCSVFile', type=str, required=True)
    parser.add_argument('--outputPathsFile', type=str, default=None)
    args = parser.parse_args()
    main(args)

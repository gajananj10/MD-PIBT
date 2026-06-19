#include "AgentDependencyGraph.h"

AgentDependencyGraph::AgentDependencyGraph(const BasicGraph& G, int seed,
                                           int max_replan, int max_bump_agents,
                                           int screen, string get_path_mode_str)
    : G(G),
      gen(mt19937(seed)),
      max_replan(max_replan),
      max_bump_agents(max_bump_agents),
      screen(screen),
      get_path_mode(get_path_mode_map.at(get_path_mode_str)) {
}

void AgentDependencyGraph::add_agent(int agent_id, vector<Path>&& all_paths) {
    this->agents.emplace_back(agent_id, std::move(all_paths));
}

bool AgentDependencyGraph::agent_exists(int agent_id) const {
    // return this->agents.find(agent_id) != this->agents.end();
    return agent_id >= 0 && agent_id < this->agents.size();
}

void AgentDependencyGraph::assert_agent_exists(int agent_id,
                                               string message) const {
    if (!this->agent_exists(agent_id)) {
        spdlog::error("{}: Agent {} does not exist in the graph.", message,
                      agent_id);
        exit(1);
    }
}

void AgentDependencyGraph::add_edge(int from, int to, EdgeType type) {
    // Ensure both agents exist
    string message = fmt::format("Adding edge ({} --> {}, type {})", from, to,
                                 EdgeTypeStr.at(type));
    this->assert_agent_exists(to, message);
    this->assert_agent_exists(from, message);

    // Ensure no existing edge exists
    for (const auto& existing_edge : this->agents[from].children) {
        if (existing_edge->to == to) {
            spdlog::error("{}: Edge already exists.", message);
            exit(1);
        }
    }

    // Edge edge(from, to, type);
    shared_ptr<Edge> edge = std::make_shared<Edge>(from, to, type);
    this->agents[from].children.push_back(edge);
    this->agents[to].parents.push_back(edge);

    if (screen > 1)
        spdlog::info("{}: Edge added.", message);
}

void AgentDependencyGraph::remove_edge(int from, int to) {
    // Ensure both agents exist
    string message = fmt::format("Removing edge ({} --> {})", from, to);
    this->assert_agent_exists(from, message);
    this->assert_agent_exists(to, message);

    // Ensure that the edge exists
    bool edge_found = false;
    for (const auto& existing_edge : agents[from].children) {
        if (existing_edge->to == to) {
            edge_found = true;
            break;
        }
    }

    if (!edge_found) {
        spdlog::error("{}: Edge does not exist.", message);
        exit(1);
    }

    // Remove from `from` agent's children
    auto& from_children = this->agents[from].children;
    from_children.erase(
        std::remove_if(
            from_children.begin(), from_children.end(),
            [to](const shared_ptr<Edge>& edge) { return edge->to == to; }),
        from_children.end());

    // Remove from `to` agent's parents
    auto& to_parents = this->agents[to].parents;
    to_parents.erase(std::remove_if(to_parents.begin(), to_parents.end(),
                                    [from](const shared_ptr<Edge>& edge) {
                                        return edge->from == from;
                                    }),
                     to_parents.end());

    if (this->screen > 1)
        spdlog::info("{}: Edge removed.", message);
}

void AgentDependencyGraph::remove_all_edges() {
    for (auto& agent : this->agents) {
        agent.children.clear();
        agent.parents.clear();
    }
}

bool AgentDependencyGraph::is_time_limit_exceeded(clock_t start_time,
                                                  double time_limit_sec) const {
    if (time_limit_sec <= 0) {
        return false;
    }
    double elapsed = (double)(std::clock() - start_time) / CLOCKS_PER_SEC;
    return elapsed >= time_limit_sec;
}

bool AgentDependencyGraph::reset(const vector<Path>& solution,
                                 const vector<vector<Task>>& goal_locations,
                                 int pibt_window_size, clock_t start_time,
                                 double time_limit_sec) {
    this->agents.clear();
    this->agents.reserve(solution.size());

    for (int k = 0; k < solution.size(); k++) {
        if (this->is_time_limit_exceeded(start_time, time_limit_sec)) {
            return false;
        }

        vector<Path> all_paths;
        bool success = this->gen_all_possible_paths(
            solution[k].front(), goal_locations[k], pibt_window_size, all_paths,
            start_time, time_limit_sec);
        if (!success) {
            return false;
        }
        this->add_agent(k, std::move(all_paths));
    }
    return true;
}

void AgentDependencyGraph::reset_path_indices() {
    for (auto& agent : this->agents) {
        agent.path_idx = 0;
    }
}

// Generate all possible paths of size `pibt_window_size` from start state.
// Return false if runtime limit is exceeded.
bool AgentDependencyGraph::gen_all_possible_paths(
    const State& start, const vector<Task>& goal_locations,
    int pibt_window_size, vector<Path>& out_paths, clock_t start_time,
    double time_limit_sec) {
    struct PathNode {
        State state;
        int parent_idx;
        int length;

        PathNode(const State& state, int parent_idx, int length)
            : state(state), parent_idx(parent_idx), length(length) {
        }
    };

    const int target_len = pibt_window_size + 1;
    vector<PathWithMeta> all_paths_with_meta;

    // Suffix cost from goal i to the end of goal chain:
    // sum_{j=i}^{n-2} h(goal_{j+1}, goal_j).
    vector<double> goal_suffix_dist(goal_locations.size(), 0.0);
    for (int i = static_cast<int>(goal_locations.size()) - 2; i >= 0; --i) {
        goal_suffix_dist[i] =
            goal_suffix_dist[i + 1] +
            this->G.get_heuristic(goal_locations[i + 1].location,
                                  goal_locations[i].location);
    }

    // Check every possible path using BFS over compact parent-linked nodes to
    // avoid copying full paths at each expansion.
    std::queue<int> q;
    vector<PathNode> nodes;
    nodes.reserve(2048);
    nodes.emplace_back(start, -1, 1);
    q.push(0);

    size_t expanded = 0;
    while (!q.empty()) {
        // Check timeout periodically to keep overhead low.
        if ((expanded & 255) == 0 &&
            this->is_time_limit_exceeded(start_time, time_limit_sec)) {
            return false;
        }
        expanded++;

        int curr_idx = q.front();
        q.pop();
        const PathNode curr_node = nodes[curr_idx];
        const State& curr_state = curr_node.state;

        // If the path has reached the desired length, add it to all_paths
        if (curr_node.length >= target_len) {
            // Trim overlong path (from rotational expansion) by taking the
            // ancestor at depth target_len.
            int capped_idx = curr_idx;
            while (nodes[capped_idx].length > target_len) {
                capped_idx = nodes[capped_idx].parent_idx;
            }

            // Reconstruct the capped path in reverse without extra temporary
            // containers.
            Path capped_path(target_len);
            int trace_idx = capped_idx;
            for (int pos = target_len - 1; pos >= 0; --pos) {
                capped_path[pos] = nodes[trace_idx].state;
                trace_idx = nodes[trace_idx].parent_idx;
            }

            // Compute path score in one pass (instead of three passes via
            // compute_path_cost + count rotations + count waits).
            double dist_to_goals = 0.0;
            int n_rotations = 0;
            int n_waits = 0;
            int goal_id = 0;
            for (int t = 0; t < target_len - 1; t++) {
                const State& s = capped_path[t];
                const State& s_next = capped_path[t + 1];
                dist_to_goals +=
                    this->G.get_weight(s.location, s_next.location);

                if (goal_id < static_cast<int>(goal_locations.size()) &&
                    (goal_locations[goal_id].orientation == -1 ||
                     s_next.orientation ==
                         goal_locations[goal_id].orientation) &&
                    s_next.location == goal_locations[goal_id].location) {
                    goal_id++;
                }

                if (s.location == s_next.location) {
                    if (s.orientation != s_next.orientation) {
                        n_rotations++;
                    } else if (!s.is_rotating && !s.is_tasking_wait) {
                        n_waits++;
                    }
                }
            }
            if (goal_id < static_cast<int>(goal_locations.size())) {
                dist_to_goals +=
                    this->G.get_heuristic(goal_locations[goal_id].location,
                                          capped_path.back().location,
                                          capped_path.back().orientation);
                dist_to_goals += goal_suffix_dist[goal_id];
            }

            all_paths_with_meta.emplace_back(
                std::move(capped_path), dist_to_goals, n_rotations, n_waits);
            continue;
        }

        // Expand to neighbors. In case of no rotation, wait + 4 directional
        // moves are considered. In case of rotation, we generate a path to each
        // of its neighboring positions with the shortest path. This can avoid
        // generating redundant path that rotate in place or rotate 270 degrees.
        if (curr_state.orientation == -1) {
            for (const State& neighbor : this->G.get_neighbors(curr_state)) {
                nodes.emplace_back(neighbor, curr_idx, curr_node.length + 1);
                q.push(static_cast<int>(nodes.size() - 1));
            }
        }
        // Consider rotation
        else {
            // Wait in place
            {
                nodes.emplace_back(curr_state.wait(), curr_idx,
                                   curr_node.length + 1);
                q.push(static_cast<int>(nodes.size() - 1));
            }

            // Rotate and move to neighbor locations
            for (int n_loc : this->G.get_neighbors(curr_state.location)) {
                // Get the shortest path to the neighbor location considering
                // rotation
                int n_ori = this->G.get_direction(curr_state.location, n_loc);
                int rotate_degree =
                    this->G.get_rotate_degree(curr_state.orientation, n_ori);
                // No rotation needed
                if (rotate_degree == 0) {
                    nodes.emplace_back(
                        State(n_loc, curr_state.timestep + 1, n_ori), curr_idx,
                        curr_node.length + 1);
                    q.push(static_cast<int>(nodes.size() - 1));
                }
                // 90 degree rotation needed
                else if (rotate_degree == 1) {
                    // Add rotation state
                    nodes.emplace_back(
                        State(curr_state.location, curr_state.timestep + 1,
                              n_ori, false, true),
                        curr_idx, curr_node.length + 1);
                    int rot_idx = static_cast<int>(nodes.size() - 1);
                    // Add move state
                    nodes.emplace_back(
                        State(n_loc, curr_state.timestep + 2, n_ori), rot_idx,
                        curr_node.length + 2);
                    q.push(static_cast<int>(nodes.size() - 1));
                }
                // 180 degree rotation needed
                else if (rotate_degree == 2) {
                    // Add first rotation state
                    // turn left
                    nodes.emplace_back(
                        State(curr_state.location, curr_state.timestep + 1,
                              (curr_state.orientation + 1) % 4, false, true),
                        curr_idx, curr_node.length + 1);
                    int rot1_idx = static_cast<int>(nodes.size() - 1);
                    // Add second rotation state
                    // turn left
                    nodes.emplace_back(
                        State(curr_state.location, curr_state.timestep + 2,
                              n_ori, false, true),
                        rot1_idx, curr_node.length + 2);
                    int rot2_idx = static_cast<int>(nodes.size() - 1);
                    // Add move state
                    nodes.emplace_back(
                        State(n_loc, curr_state.timestep + 3, n_ori), rot2_idx,
                        curr_node.length + 3);
                    q.push(static_cast<int>(nodes.size() - 1));
                }
            }
        }
    }

    // // Compute path cost, n_rotations, and n_waits for each path for sorting.
    // for (const Path& p : all_paths) {
    //     double dist_to_goals = this->compute_path_cost(p, goal_locations);
    //     int n_rotations = this->count_path_n_rotations(p);
    //     int n_waits = this->count_path_n_waits(p);
    //     all_paths_with_meta.emplace_back(
    //         PathWithMeta(p, dist_to_goals, n_rotations, n_waits));
    // }

    // Shuffle to break ties randomly
    std::shuffle(all_paths_with_meta.begin(), all_paths_with_meta.end(),
                 this->gen);

    // Sort paths by their distance to all the goal locations
    std::sort(
        all_paths_with_meta.begin(), all_paths_with_meta.end(),
        [](const PathWithMeta& p1, const PathWithMeta& p2) {
            // First prefer path with smaller distance to goals
            if (p1.dist_to_goals != p2.dist_to_goals) {
                return p1.dist_to_goals < p2.dist_to_goals;
            }

            // If tie, prefer path with fewer rotation + wait actions.
            if (p1.n_rotations + p1.n_waits != p2.n_rotations + p2.n_waits) {
                return (p1.n_rotations + p1.n_waits) <
                       (p2.n_rotations + p2.n_waits);
            }

            // If tie, prefer path with fewer wait actions.
            return p1.n_waits < p2.n_waits;
        });

    // Filter the paths s.t. no two paths have the same location-time footprint
    boost::unordered_set<Path, PathHasherLocTime, PathEqLocTime> filtered_paths;
    vector<Path> final_paths;
    filtered_paths.reserve(all_paths_with_meta.size());
    final_paths.reserve(all_paths_with_meta.size());

    for (const PathWithMeta& pm : all_paths_with_meta) {
        const Path& p = pm.path;
        if (filtered_paths.insert(p).second) {
            final_paths.push_back(p);
        }
    }

    // // Print the paths
    // spdlog::info("Generated paths for start location ({},{}), orientation
    // {}:",
    //              this->G.getRowCoordinate(start.location),
    //              this->G.getColCoordinate(start.location),
    //              start.orientation);
    // for (int i = 0; i < all_paths_vec.size(); i++) {
    //     cout << "Path " << i << ": ";
    //     for (const State& s : all_paths_vec[i]) {
    //         cout << "t=" << s.timestep << ",loc=("
    //              << this->G.getRowCoordinate(s.location) << ","
    //              << this->G.getColCoordinate(s.location) << "),ori="
    //              << s.orientation << " --> ";
    //     }
    //     cout << endl;
    // }

    out_paths = std::move(final_paths);
    return true;
}

tuple<Path, set<int>> AgentDependencyGraph::get_agent_path(
    int agent_id, int priority, const ReservationTable& rt,
    const vector<int>& agents_priority, const Path& safe_path,
    const set<int>& replanned_agents, const set<int>& ever_replanned_agents) {
    string message = fmt::format("Getting path for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    const Agent& agent = this->agents[agent_id];

    set<int> colliding_agents;

    // Already run out of paths. Return empty path for failure.
    if (agent.path_idx >= static_cast<int>(agent.all_paths.size())) {
        return make_tuple(Path(), colliding_agents);
    }

    // // This is last replan attempt. Return all wait path, if (1) it has not
    // been
    // // tried yet, and (2) the all wait path is valid.
    // if (this->agents[agent_id].n_attempt >= this->max_replan - 1 &&
    //     !this->tried_safe_path[agent_id]) {
    //     // State start = this->agents[agent_id].all_paths[0][0];
    //     // Path wait_path;
    //     // wait_path.push_back(start);
    //     // for (int t = 1; t < this->agents[agent_id].all_paths[0].size();
    //     t++)
    //     // {
    //     //     wait_path.push_back(wait_path.back().wait());
    //     // }
    //     this->agents[agent_id].n_attempt++;
    //     this->tried_safe_path[agent_id] = true;
    //     this->agents[agent_id].tried_paths.insert(safe_path);
    //     colliding_agents = rt.getConstrainedAgents(safe_path, agent_id);

    //     if (screen > 1) {
    //         spdlog::info("{}: Returning safe path on last replan attempt. "
    //                      "Colliding agents: {}",
    //                      message,
    //                      fmt::format("{}", fmt::join(colliding_agents, ",
    //                      ")));
    //     }

    //     if (this->get_path_mode == GetPathMode::AVOID_HIGH_P_AND_CURR) {
    //         if (colliding_agents.size() <= this->max_bump_agents &&
    //             !this->collides_with_higher_priority_agents(
    //                 priority, colliding_agents, agents_priority) &&
    //             !this->collides_with_replanned_agents(
    //                 colliding_agents, replanned_agents, agent_id)) {
    //             return make_tuple(safe_path, colliding_agents);
    //         } else {
    //             // Cannot even wait. Return empty path for failure.
    //             return make_tuple(Path(), colliding_agents);
    //         }
    //     } else if (this->get_path_mode == GetPathMode::AVOID_VISITED) {
    //         if (!this->collides_with_visited_agents(
    //                 colliding_agents, ever_replanned_agents, agent_id) &&
    //             !this->collides_with_replanned_agents(
    //                 colliding_agents, replanned_agents, agent_id)) {
    //             return make_tuple(safe_path, colliding_agents);
    //         } else {
    //             // Cannot even wait. Return empty path for failure.
    //             return make_tuple(Path(), colliding_agents);
    //         }
    //     } else {
    //         spdlog::error("{}: Unknown get_path_mode.", message);
    //         exit(1);
    //     }
    // }

    // Try to find the first valid path.
    Path res;
    bool success = false;
    while (agent.path_idx < static_cast<int>(agent.all_paths.size())) {
        // Get the next path.
        res = agent.all_paths[agent.path_idx];

        // Print the path
        if (this->screen > 1) {
            string path_str;
            for (const State& s : res) {
                path_str += fmt::format(
                    "(t={},loc=({},{}),ori={}) --> ", s.timestep,
                    this->G.getRowCoordinate(s.location),
                    this->G.getColCoordinate(s.location), s.orientation);
            }
            spdlog::info("Agent {} trying candidate path at index {}: {}",
                         agent_id, agent.path_idx, path_str);
        }

        // Increment path_idx
        this->agents[agent_id].path_idx++;

        // Check if the path is valid in the reservation table
        colliding_agents = rt.getConstrainedAgents(res, agent_id);

        if (this->get_path_mode == GetPathMode::AVOID_VISITED) {
            // Current path is not constrained and it is different from tried
            // paths in terms of location-time footprint
            if (colliding_agents.size() <= this->max_bump_agents &&
                !this->collides_with_visited_agents(
                    colliding_agents, ever_replanned_agents, agent_id) &&
                !this->collides_with_replanned_agents(
                    colliding_agents, replanned_agents, agent_id)) {
                // Found a valid path
                success = true;
                break;
            }
        } else if (this->get_path_mode == GetPathMode::AVOID_HIGH_P_AND_CURR) {
            // Current path is not constrained by higher-priority agents and
            // replanned agents, and it is different from tried paths in terms
            // of location-time footprint
            if (colliding_agents.size() <= this->max_bump_agents &&
                !this->collides_with_higher_priority_agents(
                    priority, colliding_agents, agents_priority) &&
                !this->collides_with_replanned_agents(
                    colliding_agents, replanned_agents, agent_id)) {
                // Found a valid path
                success = true;
                break;
            }
        } else {
            spdlog::error("{}: Unknown get_path_mode.", message);
            exit(1);
        }
    }

    if (!success) {
        // No valid path found
        res = Path();
    }

    return make_tuple(res, colliding_agents);
}

bool AgentDependencyGraph::collides_with_higher_priority_agents(
    int priority, const set<int>& colliding_agents,
    const vector<int>& agents_priority) {
    for (int a : colliding_agents) {
        // If agent_id is colliding with a higher-priority agent a or a has no
        // replan attempts left, declare conflict.
        if (agents_priority[a] < priority ||
            this->agents[a].n_attempt >= this->max_replan) {
            if (this->screen > 1) {
                spdlog::info("Collides with higher-priority or no-attempt-left "
                             "agent {} (priority {}, attempts {}/{}).",
                             a, agents_priority[a], this->agents[a].n_attempt,
                             this->max_replan);
            }
            return true;
        }
    }
    return false;
}

bool AgentDependencyGraph::collides_with_replanned_agents(
    const set<int>& colliding_agents, const set<int>& replanned_agents,
    int agent_id) {
    for (int a : colliding_agents) {
        // agent_id is colliding with a replanned agent a and a is not itself.
        if (a != agent_id &&
            replanned_agents.find(a) != replanned_agents.end()) {
            if (this->screen > 1) {
                spdlog::info("Collides with curr-call-stack agent {}.", a);
            }
            return true;
        }
    }
    return false;
}

bool AgentDependencyGraph::collides_with_visited_agents(
    const set<int>& colliding_agents, const set<int>& ever_replanned_agents,
    int agent_id) {
    for (int a : colliding_agents) {
        // agent_id is colliding with a visited agent a.
        if (a != agent_id &&
            ever_replanned_agents.find(a) != ever_replanned_agents.end()) {
            return true;
        }
    }
    return false;
}

double AgentDependencyGraph::compute_path_cost(
    const Path& path, const vector<Task>& goal_locations) {
    double dist = 0;

    // Agents may have arrived at their goal on the path. Find the first
    // goal_id that not reached, then compute heuristic from there.
    int goal_id = 0;

    // First compute the total edge weights of each path
    for (int t = 0; t < path.size() - 1; t++) {
        dist += this->G.get_weight(path[t].location, path[t + 1].location);
        // path arrived at the current goal.
        if (goal_id < goal_locations.size() &&
            (goal_locations[goal_id].orientation == -1 ||
             path[t + 1].orientation == goal_locations[goal_id].orientation) &&
            path[t + 1].location == goal_locations[goal_id].location) {
            goal_id++;
        }
    }

    if (goal_id >= goal_locations.size()) {
        return dist;  // all goals reached
    }

    // Then add the heuristic distances to each unreached goal location
    dist +=
        this->G.get_heuristic(goal_locations[goal_id].location,
                              path.back().location, path.back().orientation);
    for (int i = goal_id; i < goal_locations.size() - 1; i++) {
        double h = this->G.get_heuristic(goal_locations[i + 1].location,
                                         goal_locations[i].location);
        dist += h;
    }

    return dist;
}

int AgentDependencyGraph::count_path_n_waits(const Path& path) {
    int n_waits = 0;
    for (int t = 0; t < path.size() - 1; t++) {
        if (path[t].location == path[t + 1].location &&
            path[t].orientation == path[t + 1].orientation &&
            !path[t].is_rotating && !path[t].is_tasking_wait) {
            n_waits++;
        }
    }
    return n_waits;
}

int AgentDependencyGraph::count_path_n_rotations(const Path& path) {
    int n_rotations = 0;
    for (int t = 0; t < path.size() - 1; t++) {
        if (path[t].location == path[t + 1].location &&
            path[t].orientation != path[t + 1].orientation) {
            n_rotations++;
        }
    }
    return n_rotations;
}

// Get the attempt count of an agent
int AgentDependencyGraph::get_agent_n_attempt(int agent_id) const {
    string message =
        fmt::format("Getting attempt count for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);
    return this->agents.at(agent_id).n_attempt;
}

void AgentDependencyGraph::increment_agent_n_attempt(int agent_id) {
    string message =
        fmt::format("Incrementing attempt count for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);
    this->agents[agent_id].n_attempt++;
}

int AgentDependencyGraph::get_agent_path_index(int agent_id) const {
    string message = fmt::format("Getting path index for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);
    return this->agents.at(agent_id).path_idx;
}

const vector<Path>& AgentDependencyGraph::get_agent_all_paths(
    int agent_id) const {
    string message = fmt::format("Getting all paths for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);
    return this->agents.at(agent_id).all_paths;
}

int AgentDependencyGraph::get_latest_parent(int agent_id) {
    string message =
        fmt::format("Getting latest parent for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    // Ensure that the agent has parents
    if (this->agents.at(agent_id).parents.empty()) {
        spdlog::error("{}: Agent has no parents.", message);
        exit(1);
    }

    int latest_parent = this->agents.at(agent_id).parents.back()->from;
    return latest_parent;
}

int AgentDependencyGraph::get_earliest_parent(int agent_id) {
    string message =
        fmt::format("Getting earliest parent for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    // Ensure that the agent has parents
    if (this->agents.at(agent_id).parents.empty()) {
        spdlog::error("{}: Agent has no parents.", message);
        exit(1);
    }

    int earliest_parent = this->agents.at(agent_id).parents.front()->from;
    return earliest_parent;
}

int AgentDependencyGraph::get_random_parent(int agent_id) {
    string message =
        fmt::format("Getting random parent for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    // Ensure that the agent has parents
    if (this->agents.at(agent_id).parents.empty()) {
        spdlog::error("{}: Agent has no parents.", message);
        exit(1);
    }

    std::uniform_int_distribution<> dis(
        0, this->agents.at(agent_id).parents.size() - 1);
    int random_index = dis(this->gen);
    int random_parent = this->agents.at(agent_id).parents[random_index]->from;
    return random_parent;
}

int AgentDependencyGraph::get_parent(WinPIBTParentSelection strategy,
                                     int agent_id) {
    switch (strategy) {
        case WinPIBTParentSelection::RANDOM:
            return this->get_random_parent(agent_id);
        case WinPIBTParentSelection::EARLIEST:
            return this->get_earliest_parent(agent_id);
        case WinPIBTParentSelection::LATEST:
            return this->get_latest_parent(agent_id);
        default:
            spdlog::error("Unknown parent selection strategy.");
            exit(1);
    }
}

bool AgentDependencyGraph::has_parent(int agent_id) const {
    string message = fmt::format("Checking if agent {} has parents", agent_id);
    this->assert_agent_exists(agent_id, message);

    return !this->agents.at(agent_id).parents.empty();
}

void AgentDependencyGraph::remove_dependency(int curr_agent,
                                             vector<int>& affected_agents) {
    string message =
        fmt::format("Removing dependency for agent {}", curr_agent);
    this->assert_agent_exists(curr_agent, message);

    // Add current agent to affected_agents
    affected_agents.push_back(curr_agent);

    // Recursively remove all hard descendants of `curr_agent`
    deque<shared_ptr<Edge>> out_edges(this->agents[curr_agent].children);
    for (const auto& child_edge : out_edges) {
        int child_agent = child_edge->to;
        if (child_edge->type == EdgeType::HARD) {
            this->remove_edge(curr_agent, child_agent);
            this->agents[child_agent].path_idx = 0;  // reset path index
            this->remove_dependency(child_agent, affected_agents);
        } else {
            // Just remove the soft edge
            this->remove_edge(curr_agent, child_agent);
        }
    }
}

void AgentDependencyGraph::convert_dependency(vector<int> agents) {
    for (int agent_id : agents) {
        string message =
            fmt::format("Converting dependency for agent {}", agent_id);
        this->assert_agent_exists(agent_id, message);

        // Convert all incoming soft edges to hard edges
        for (auto& parent_edge : this->agents[agent_id].parents) {
            if (parent_edge->type == EdgeType::SOFT) {
                // this->convert_edge_soft_to_hard(parent_edge);
                parent_edge->type = EdgeType::HARD;
                if (screen > 1) {
                    spdlog::info(
                        "{}: Converted edge ({} --> {}) from SOFT to HARD.",
                        message, parent_edge->from, parent_edge->to);
                }
            }
        }
    }
}

int AgentDependencyGraph::n_hard_parents(int agent_id) const {
    string message =
        fmt::format("Getting number of hard parents for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    int count = 0;
    const Agent& agent = this->agents.at(agent_id);
    for (const auto& parent_edge : agent.parents) {
        if (parent_edge->type == EdgeType::HARD) {
            count++;
        }
    }
    return count;
}

vector<int> AgentDependencyGraph::get_all_parents(int agent_id) const {
    string message = fmt::format("Getting all parents for agent {}", agent_id);
    this->assert_agent_exists(agent_id, message);

    vector<int> parent_ids;
    const Agent& agent = this->agents.at(agent_id);
    for (const auto& parent_edge : agent.parents) {
        parent_ids.push_back(parent_edge->from);
    }
    return parent_ids;
}

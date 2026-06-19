#include "MDPIBT.h"

MDPIBT::MDPIBT(const BasicGraph& G, SingleAgentSolver& path_planner,
                       int num_of_agents, int seed, int screen,
                       bool consider_rotation, int window,
                       int simulation_window, int pibt_window_size,
                       int pibt_sim_window, int max_replan, int max_bump_agents,
                       bool allow_replan_l2h, bool allow_multiple_hard_fail,
                       bool add_soft_edges, string get_path_mode_str,
                       string order_strategy_str,
                       string SF_parent_selection_str,
                       string HF_parent_selection_str)
    : MAPFSolver(G, path_planner, num_of_agents, seed, screen,
                 consider_rotation, window, simulation_window),
      pibt_window_size(pibt_window_size),
      pibt_sim_window(pibt_sim_window),
      max_replan(max_replan),
      allow_replan_l2h(allow_replan_l2h),
      allow_multiple_hard_fail(allow_multiple_hard_fail),
      add_soft_edges(add_soft_edges),
      safe_rt(ReservationTable(G)),
      dep_graph(AgentDependencyGraph(G, seed, max_replan, max_bump_agents,
                                     screen, get_path_mode_str)),
      order_strategy(pibt_agent_sort_map.at(order_strategy_str)),
      SF_parent_selection(parent_selection_map.at(SF_parent_selection_str)),
      HF_parent_selection(parent_selection_map.at(HF_parent_selection_str)) {
    // Randomly sample tie breakers from 0 to 1. Tie breakers shall not change
    // during the simulation.
    this->tie_breakers.resize(this->num_of_agents);
    std::uniform_real_distribution<double> dist(0.0, 1.0);
    for (int i = 0; i < this->num_of_agents; i++) {
        this->tie_breakers[i] = dist(this->gen);
    }

    // Order of agents
    this->agents.resize(num_of_agents);
    for (int i = 0; i < num_of_agents; i++) {
        this->agents[i] = i;
    }

    this->agents_priority.resize(num_of_agents, -1);

    this->solution_found = false;
}

bool MDPIBT::run(const vector<State>& starts,
                     const vector<vector<Task>>& goal_locations, int time_limit,
                     const vector<int>& waited_time,
                     const vector<int>& elapsed_since_last_task) {
    // set timer
    this->start = std::clock();
    int num_of_agents = starts.size();
    this->time_limit = time_limit;

    // rt keeps track of the most recent planned paths
    rt.num_of_agents = num_of_agents;
    rt.map_size = G.size();
    rt.k_robust = k_robust;
    rt.hold_endpoints = hold_endpoints;
    rt.use_cat = false;
    rt.prioritize_start = false;
    // rt.window = this->window;

    // safe_rt keeps track of the safe paths
    safe_rt.num_of_agents = num_of_agents;
    safe_rt.map_size = G.size();
    safe_rt.k_robust = k_robust;
    safe_rt.hold_endpoints = hold_endpoints;
    safe_rt.use_cat = false;
    safe_rt.prioritize_start = false;
    // safe_rt.window = this->window;

    // For now we don't use the single agent planner. We might use it in future
    // versions. Keep these for now.
    // TODO: Appropriately set the window size
    // path_planner.window = window;
    // path_planner.prioritize_start = false;
    // path_planner.hold_endpoints = hold_endpoints;
    // path_planner.travel_times.clear();
    // path_planner.consider_task_wait = consider_task_wait;

    if (solution.size() == 0)
        solution.resize(num_of_agents);

    if (this->safe_solution.size() == 0)
        this->safe_solution.resize(num_of_agents);

    // Remember which goals are reached
    n_goals_reached = 0;
    int n_goals = 0;
    for (auto goals : goal_locations) {
        n_goals += goals.size();
    }
    // `goals_mem` is a memory of goals for each agent. Reached goals will be
    // removed.
    this->goals_mem = goal_locations;

    // Remember the start states
    this->starts = starts;

    // Initialize the agent queue
    this->agent_queue = IntDequeSet(this->num_of_agents);

    // Clear previous solutions, if any
    for (int i = 0; i < num_of_agents; i++) {
        solution[i].clear();
        // Initialize the solution with the start state
        solution[i] = Path(1, this->starts[i]);
    }

    // When we use SMART, we need to clear out inheritated solutions as we
    // disallow inheriting solutions over different runs because of execution
    // uncertainty.
    if (this->scenario == "SMART") {
        this->safe_solution.clear();
        this->safe_solution.resize(num_of_agents);
    } else {
        if (this->safe_solution.size() == 0)
            this->safe_solution.resize(num_of_agents);
    }

    // Run until all goals are reached or planning window of RHCR is exceeded.
    int t = 0;  // timestep
    while (n_goals_reached < n_goals && t < window) {
        // Each iteration plans from t to t + pibt_window_size
        if (screen > 1) {
            spdlog::info("Planning from windowed timestep {} to {}.", t,
                         t + this->pibt_window_size);
        }

        // Clear relevant data from prior pibt planning window
        this->curr_solution.clear();
        this->curr_solution.resize(num_of_agents);
        for (int i = 0; i < num_of_agents; i++) {
            // Initialize the this->curr_solution with the start state
            this->curr_solution[i] = Path(1, this->starts[i]);
        }
        this->rt.clear();
        this->safe_rt.clear();
        this->rt.window = t + this->pibt_window_size;
        this->safe_rt.window = t + this->pibt_window_size;

        // Inherit safe paths from the previous pibt planning window.
        this->init_safe_paths(t);

        // Ensure that the safe solution is collision-free
        if (screen > 1 && !this->validate_solution(this->safe_solution)) {
            spdlog::error("Safe solution is invalid at timestep {}. ", t);
            this->print_solution(this->safe_solution);
            exit(1);
        }

        // Print initial solution
        if (screen > 1) {
            spdlog::info("Initial safe solution:");
            this->print_solution(this->safe_solution);
        }

        // Reset the dependency graph, ever replanned agents.
        clock_t path_gen_start = std::clock();
        bool reset_success = this->dep_graph.reset(
            this->curr_solution, this->goals_mem, this->pibt_window_size,
            this->start, this->time_limit);
        this->path_generation_time +=
            (double)(std::clock() - path_gen_start) / CLOCKS_PER_SEC;
        if (!reset_success) {
            this->solution_found = false;
            this->runtime = (double)(std::clock() - this->start) /
                            CLOCKS_PER_SEC;
            if (screen > 0) {
                spdlog::warn("MDPIBT: path generation exceeded time limit. "
                             "curr time {}, time limit {}.",
                             this->runtime, this->time_limit);
                this->print_results();
            }
            this->update_fallback_path();
            return false;
        }
        this->ever_replanned_agents.clear();

        // Planning
        auto agents_cmp = [&](int a, int b) {
            int loc_a = this->starts[a].location;
            int loc_b = this->starts[b].location;
            int ori_a = this->starts[a].orientation;
            int ori_b = this->starts[b].orientation;

            // Prefer agents that have at least one goal.
            // a has no goal and b has some goals, prefer b.
            if (this->goals_mem[a].empty() && !this->goals_mem[b].empty())
                return false;
            // a has some goals and b has no goals, prefer a.
            else if (!this->goals_mem[a].empty() && this->goals_mem[b].empty())
                return true;

            // Both agents have goals. Compare the distance to their first
            // goals, plus the distance from the first goal to the rest of
            // the goals, if any.
            double dist_a = this->G.get_heuristic(
                this->goals_mem[a][0].location, loc_a, ori_a);
            double dist_b = this->G.get_heuristic(
                this->goals_mem[b][0].location, loc_b, ori_b);
            for (size_t i = 1; i < this->goals_mem[a].size(); i++) {
                dist_a +=
                    this->G.get_heuristic(this->goals_mem[a][i].location,
                                          this->goals_mem[a][i - 1].location);
            }
            for (size_t i = 1; i < this->goals_mem[b].size(); i++) {
                dist_b +=
                    this->G.get_heuristic(this->goals_mem[b][i].location,
                                          this->goals_mem[b][i - 1].location);
            }
            if (this->order_strategy == PIBTAgentOrder::DISTANCE_TO_GOAL) {
                // Prefer the agent with smaller distance to its goal
                if (dist_a != dist_b)
                    return dist_a < dist_b;

                // If tie, break ties by elapsed time
                if (elapsed_since_last_task[a] != elapsed_since_last_task[b])
                    return elapsed_since_last_task[a] >
                           elapsed_since_last_task[b];
            } else if (this->order_strategy == PIBTAgentOrder::ELAPSED_TIME) {
                // Prefer the agents that have elapsed longer since last
                // finishing a task.
                if (elapsed_since_last_task[a] != elapsed_since_last_task[b])
                    return elapsed_since_last_task[a] >
                           elapsed_since_last_task[b];

                // If tie, prefer the agent with smaller distance to its goal
                if (dist_a != dist_b)
                    return dist_a < dist_b;
            } else if (this->order_strategy == PIBTAgentOrder::AGEND_ID) {
                return a < b;  // Sort by agent id, basically no sorting
            }

            // Finally, break ties randomly using tie breakers
            return this->tie_breakers[a] < this->tie_breakers[b];
        };

        std::sort(agents.begin(), agents.end(), agents_cmp);
        // Remember the priority order of each agent.
        for (int i = 0; i < num_of_agents; i++) {
            this->agents_priority[this->agents[i]] = i;
        }

        for (int k : agents) {
            // An agent is considered "not planned" if it is not been visited
            // before.
            if (screen > 1) {
                spdlog::info(
                    "Ever replanned agents: {}",
                    fmt::format("{}",
                                fmt::join(this->ever_replanned_agents, ", ")));
            }
            if (this->dep_graph.get_agent_n_attempt(k) == 0 &&
                this->goals_mem[k].size() > 0) {
                // Determine the start loc and goals
                if (this->goals_mem[k].empty()) {
                    spdlog::warn("No goals left for agent {}.", k);
                    continue;
                }
                if (screen > 1) {
                    State start = this->starts[k];
                    vector<Task> goals = this->goals_mem[k];
                    string goals_str = "";
                    for (const auto& goal : goals) {
                        goals_str +=
                            fmt::format("loc=({},{}),ori={} -> ",
                                        this->G.getRowCoordinate(goal.location),
                                        this->G.getColCoordinate(goal.location),
                                        goal.orientation);
                    }
                    spdlog::info("Start win_pibt for agent {} from location "
                                 "({},{}) at timestep {} with goals: {}",
                                 k, this->G.getRowCoordinate(start.location),
                                 this->G.getColCoordinate(start.location),
                                 start.timestep, goals_str);
                }
                this->replanned_agents.clear();
                this->hard_failed_agents.clear();
                bool success = win_pibt_funct(k, this->agents_priority[k]);
                this->update_safe_paths();
                this->ever_replanned_agents.insert(
                    this->replanned_agents.begin(),
                    this->replanned_agents.end());

                // Each agent should always have a safe path.
                if (screen > 1) {
                    for (int a : this->agents) {
                        if (this->safe_solution[a].empty() ||
                            this->safe_solution[a].back().timestep <
                                t + this->pibt_window_size) {
                            this->print_solution(this->safe_solution);
                            spdlog::error("Agent {} has no safe path after "
                                          "win_pibt_funct.",
                                          a);
                            exit(1);
                        }
                    }
                }

                // Time limit exceeded
                if (!success) {
                    this->solution_found = false;
                    this->runtime =
                        (double)(std::clock() - start) / CLOCKS_PER_SEC;
                    if (screen > 1) {
                        spdlog::warn(
                            "Failed to plan for agent {} at timestep {}.", k,
                            t);
                        this->print_results();
                    }
                    this->update_fallback_path();
                    this->safe_solution.clear();
                    return false;
                }
            }
        }

        if (this->screen > 1) {
            spdlog::info("Finished planning for windowed timestep {} to {}.", t,
                         t + this->pibt_window_size);
        }

        // Record the number of agents that exceeded max replans
        for (int a = 0; a < num_of_agents; a++) {
            if (this->dep_graph.get_agent_n_attempt(a) >= this->max_replan) {
                this->n_max_replan_exceeded++;
            }
        }

        // Acting
        if (screen > 1) {
            spdlog::info("Executing from windowed timestep {} to {}.", t,
                         t + this->pibt_sim_window);
        }
        for (int k = 0; k < num_of_agents; k++) {
            for (int t_ = 1; t_ < this->pibt_sim_window + 1; t_++) {
                State state = this->safe_solution[k][t_];

                // Check for any goals reached
                auto curr_goal = this->goals_mem[k].begin();
                if (!this->goals_mem[k].empty() &&
                    state.location == curr_goal->location &&
                    (curr_goal->orientation == -1 ||
                     state.orientation == curr_goal->orientation)) {
                    this->goals_mem[k].erase(this->goals_mem[k].begin());
                    n_goals_reached++;
                }
            }
        }

        // Incrementally construct the final solution by appending to the
        // current solution.
        for (int k = 0; k < num_of_agents; k++) {
            // Append the new path to the current solution
            this->solution[k].insert(
                this->solution[k].end(), this->safe_solution[k].begin() + 1,
                this->safe_solution[k].begin() + this->pibt_sim_window + 1);
        }

        // Update the starts for the next iteration
        for (int k = 0; k < num_of_agents; k++) {
            this->starts[k] = this->solution[k].back();
        }

        // Print the content of goal_mem:
        if (screen > 1) {
            spdlog::info("Goals memory after executing from {} to {}:", t,
                         t + this->pibt_sim_window);
            this->print_goals(this->goals_mem);
        }

        if (screen > 1) {
            spdlog::info("End planning from windowed timestep {} to {}. "
                         "Current solution:",
                         t, t + this->pibt_window_size);
            this->print_solution(this->safe_solution);
            if (!this->validate_solution(this->safe_solution)) {
                spdlog::error("Current solution is not valid");
            }

            spdlog::info("Current final solution:");
            this->print_solution(this->solution);
            if (!this->validate_solution(this->solution)) {
                spdlog::error("Current final solution is not valid");
            }
        }

        t += this->pibt_sim_window;
    }

    this->solution_found = true;
    this->runtime = (double)(std::clock() - start) / CLOCKS_PER_SEC;
    if (this->screen > 0) {
        this->print_results();
    }
    return true;  // All goals are reached or window exceeded
}

void MDPIBT::update_fallback_path() {
    for (int k = 0; k < num_of_agents; k++) {
        // For non-SMART system, use the best windowed path as the fallback path
        // for each agent.
        if (this->scenario != "SMART") {
            // If agent exist, use the best path
            if (this->dep_graph.agent_exists(k)) {
                this->solution[k] = this->dep_graph.get_agent_all_paths(k)[0];
            }
            else {
                while (this->solution[k].back().timestep <= this->window) {
                    this->solution[k].push_back(this->solution[k].back().wait());
                }
            }
        }
        // For SMART system, use all wait. The fallback path here is not used
        // so it does not matter.
        else {
            while (this->solution[k].back().timestep <= this->window) {
                this->solution[k].push_back(this->solution[k].back().wait());
            }
        }
    }
}

// Reset safe solution paths to all waits for all agents.
// Inherit from the previous run if any.
void MDPIBT::init_safe_paths(int start_t) {
    // We need a different `sim_window` to get the safe path depending on the
    // scenario. For SMART, we do not allow inheriting solutions over different
    // runs, so we only get the safe path for the current planning window. For
    // other scenarios, we allow inheriting solutions over different runs, so we
    // need to get the safe path for the entire simulation window to ensure
    // continuity of the safe path across different runs.
    int safe_path_sim_window = (this->scenario == "SMART")
                                   ? this->pibt_sim_window
                                   : this->simulation_window;

    for (int i = 0; i < num_of_agents; i++) {
        if (this->safe_solution[i].empty() || !this->solution_found) {
            if (screen > 1) {
                spdlog::info(
                    "MDPIBT::run: No inherited solution for agent {}. "
                    "Initializing with all waits.",
                    i);
            }
            this->safe_solution[i] = Path(1, this->starts[i]);
            for (int t = 0; t < this->pibt_window_size; t++) {
                this->safe_solution[i].push_back(
                    this->safe_solution[i].back().wait());
            }
        } else {
            if (screen > 1) {
                spdlog::info(
                    "MDPIBT::run: Inheriting solution for agent {} from "
                    "previous run.",
                    i);
            }
            // Remove commited actions from previous run, and append waits
            for (int t = 0; t < safe_path_sim_window; t++) {
                if (this->safe_solution[i].size() > 1)
                    this->safe_solution[i].erase(
                        this->safe_solution[i].begin());
            }

            // If there are no more actions left, there is a problem with
            // simulation window vs planning window
            if (this->safe_solution[i].size() == 0) {
                spdlog::error(
                    "MDPIBT::run: safe solution of agent {} is empty "
                    "after removing commited actions. Please ensure that "
                    "the simulation window {} is smaller than or equal to the "
                    "MD-PIBT planning window {}.",
                    i, safe_path_sim_window, this->pibt_window_size);
                exit(1);
            }

            // Append waits to the end to make up the window size
            while (this->safe_solution[i].size() < this->pibt_window_size + 1) {
                this->safe_solution[i].push_back(
                    this->safe_solution[i].back().wait());
            }
        }

        // We need to ensure the timestep is correct (i.e. from `t` to `t +
        // pibt_window_size`) for the inherited safe solution, as it will be
        // added to the reservation table and used for collision checking in
        // the current run.
        for (int dt = 0; dt < this->safe_solution[i].size(); dt++) {
            this->safe_solution[i][dt].timestep = start_t + dt;
        }

        // Reserve the safe paths in both rt. Note that in `rt`:
        // 1. we add the paths to the reservation table, but do not add them to
        // `this->curr_solution`.
        // 2. Safe paths remain in the reservation table until they are replaced
        // by new planned paths.
        // 3. a_i's safe path will be ignored when planning for a_i.
        this->rt.insertPath2CT(this->safe_solution[i], i);

        // In safe_rt, safe paths are kept until the end of each win_pibt_funct
        // call.
        this->safe_rt.insertPath2CT(this->safe_solution[i], i);
    }
}

bool MDPIBT::win_pibt_funct(int a_i, int a_i_priority) {
    // Clear agent queue
    this->agent_queue.clear();
    this->agent_queue.push_back(a_i);

    while (!this->agent_queue.empty()) {
        if (screen > 1) {
            // Print content of agent queue
            string queue_str = "Current agent queue: ";
            for (const auto& agent_id : this->agent_queue) {
                queue_str += fmt::format("{} ", agent_id);
            }
            spdlog::info("{}", queue_str);
        }
        int curr_agent = this->agent_queue.front();
        State start_state = this->curr_solution[curr_agent].front();
        this->dep_graph.increment_agent_n_attempt(curr_agent);

        if (screen > 1) {
            spdlog::info(
                "Planning for agent {} from location ({},{}) at "
                "timestep {}, with path index {}. Curr-call-stack agents: {}. "
                "All visited agents: {}",
                curr_agent, this->G.getRowCoordinate(start_state.location),
                this->G.getColCoordinate(start_state.location),
                start_state.timestep,
                this->dep_graph.get_agent_path_index(curr_agent),
                fmt::format("{}", fmt::join(this->replanned_agents, ", ")),
                fmt::format("{}",
                            fmt::join(this->ever_replanned_agents, ", ")));
        }

        // Check if the current agent has planned.
        if (this->replanned_agents.find(curr_agent) !=
            this->replanned_agents.end()) {
            spdlog::error("Agent {} has already planned.", curr_agent);
            exit(1);
        }

        // // Debug: Rebuild reservation table using current reserved paths
        // this->rt.clear();
        // if (this->screen > 1) {
        //     spdlog::info("Rebuilding reservation table for agent {}.",
        //                  curr_agent);
        //     this->print_solution(this->curr_solution);
        // }
        // this->rt.build(this->curr_solution, initial_constraints, curr_agent);

        // Obtain the next valid path of curr_agent
        Path curr_path;
        set<int> colliding_agents;
        std::tie(curr_path, colliding_agents) = this->dep_graph.get_agent_path(
            curr_agent, a_i_priority, this->rt, this->agents_priority,
            this->safe_solution[curr_agent], this->replanned_agents,
            this->ever_replanned_agents);

        if (screen > 1) {
            string path_str;
            for (const auto& state : curr_path) {
                path_str +=
                    fmt::format("t={},loc=({},{}),ori={} --> ", state.timestep,
                                this->G.getRowCoordinate(state.location),
                                this->G.getColCoordinate(state.location),
                                state.orientation);
            }
            spdlog::info("Obtained path for agent {}: {}", curr_agent,
                         path_str);
        }

        int curr_n_attempt = this->dep_graph.get_agent_n_attempt(curr_agent);
        // Failed to find a valid path for curr_agent
        if (curr_path.empty()) {
            if (screen > 1) {
                spdlog::info("Agent {} failed to find a valid path.",
                             curr_agent);
            }

            // We have replan attempts left. Ask the latest parent to replan.
            if (this->allow_replan_l2h && curr_n_attempt < this->max_replan) {
                if (screen > 1) {
                    spdlog::info("Agent {} has {} replan attempts left. Asking "
                                 "latest parent to replan.",
                                 curr_agent, this->max_replan - curr_n_attempt);
                }

                // Obtain the "lastest parent" of the current agent.
                int parent = this->dep_graph.get_parent(
                    this->SF_parent_selection, curr_agent);

                if (screen > 1) {
                    spdlog::info("{} parent of agent {} is agent {}.",
                                 win_pibt_parent_selection_names.at(
                                     this->SF_parent_selection),
                                 curr_agent, parent);
                }

                this->remove_dependency(parent, start_state);

                // Insert parent to queue and jump to it.
                this->agent_queue.push_front(parent);

                // Remove curr_agent from replanned agents, if it is there
                this->replanned_agents.erase(curr_agent);
            }
            // We have no replan attempts left. Force curr_agent to use safe
            // path.
            else {
                if (screen > 1) {
                    spdlog::info("Agent {} has no replan attempts left. "
                                 "Forcing it to safe path.",
                                 curr_agent);
                }

                if (this->dep_graph.has_parent(curr_agent)) {
                    int parent = this->dep_graph.get_parent(
                        this->HF_parent_selection, curr_agent);

                    if (screen > 1) {
                        spdlog::info("{} parent of agent {} is agent {}.",
                                     win_pibt_parent_selection_names.at(
                                         this->HF_parent_selection),
                                     curr_agent, parent);
                    }

                    // Remove dependency edges
                    this->remove_dependency(parent, start_state);

                    // Also remove dependency for hard parents of curr_agent
                    for (int p : this->dep_graph.get_all_parents(curr_agent)) {
                        this->remove_dependency(p, start_state);
                    }

                    // Insert parent to queue, and jump to it.
                    this->agent_queue.push_front(parent);

                    if (screen > 1) {
                        spdlog::info(
                            "Inserted agent {} to the front of the queue.",
                            parent);
                    }
                }

                // Force curr_agent to safe path
                this->reserve_path(this->safe_solution[curr_agent], curr_agent,
                                   start_state.timestep);
                this->hard_failed_agents.insert(curr_agent);

                // If multiple hard failures are allowed, we need to declare
                // `curr_agent` as an agent that can be bumped into by other
                // agents in the same call stack.
                if (this->allow_multiple_hard_fail)
                    this->replanned_agents.erase(curr_agent);
                else
                    this->replanned_agents.insert(curr_agent);

                // // Print content of agent queue
                // string queue_str = fmt::format(
                //     "Attempting to remove agent {} from queue: ",
                //     curr_agent);
                // for (const auto& agent_id : this->agent_queue) {
                //     queue_str += fmt::format("{} ", agent_id);
                // }
                // spdlog::info("{}", queue_str);

                // Remove curr_agent from queue
                this->agent_queue.erase(curr_agent);
            }

            continue;
        }

        // Add soft edge. Check for conflicts with safe paths.
        set<int> soft_colliding_agents =
            this->safe_rt.getConstrainedAgents(curr_path, curr_agent);
        // Only keep agents that planned in current call stack in
        // soft_colliding_agents
        // for (auto it = soft_colliding_agents.begin();
        //      it != soft_colliding_agents.end();) {
        //     int a_k = *it;
        //     if (this->replanned_agents.find(a_k) ==
        //         this->replanned_agents.end()) {
        //         it = soft_colliding_agents.erase(it);
        //     } else {
        //         ++it;
        //     }
        // }

        if (screen > 1) {
            spdlog::info(
                "Checking for hard/soft collisions of agent {}'s "
                "path. Hard colliding agents: {}; Soft colliding "
                "agents: {}.",
                curr_agent,
                fmt::format("{}", fmt::join(colliding_agents, ", ")),
                fmt::format("{}", fmt::join(soft_colliding_agents, ", ")));
        }

        for (int a_k : colliding_agents) {
            // If a_k is not yet planned in the current call stack. Add a hard
            // edge
            if (this->replanned_agents.find(a_k) ==
                    this->replanned_agents.end() &&
                this->goals_mem[a_k].size() > 0) {
                this->dep_graph.add_edge(curr_agent, a_k, EdgeType::HARD);
                this->agent_queue.push_back(a_k);

                if (screen > 1) {
                    spdlog::info("Adding hard edge for agents {} --> {}.",
                                 curr_agent, a_k);
                    if (this->hard_failed_agents.find(a_k) !=
                        this->hard_failed_agents.end()) {
                        spdlog::info("Previously failed agent {} is being "
                                     "bumped into again.",
                                     a_k);
                    }
                }
            }
        }

        // While replicating EPIBT behaviors, we don't need soft edges.
        if (this->add_soft_edges) {
            for (int a_k : soft_colliding_agents) {
                // Add a soft edge if:
                // 1. a_k is not curr_agent
                // 2. a_k has already planned in the current call stack
                if (a_k != curr_agent &&
                    // colliding_agents.find(a_k) == colliding_agents.end() &&
                    this->replanned_agents.find(a_k) !=
                        this->replanned_agents.end()) {
                    this->dep_graph.add_edge(curr_agent, a_k, EdgeType::SOFT);
                    if (screen > 1) {
                        spdlog::info("Adding soft edge for agents {} --> {}.",
                                     curr_agent, a_k);
                    }
                }
            }
        }

        // Found a valid path for curr_agent
        if (screen > 1) {
            spdlog::info("Agent {} found a valid path.", curr_agent);
        }
        // We need to release the safe path first, then reserve the new path.
        this->release_path(this->safe_solution[curr_agent], curr_agent,
                           start_state.timestep);
        this->reserve_path(curr_path, curr_agent, start_state.timestep);
        this->replanned_agents.insert(curr_agent);
        this->agent_queue.erase(curr_agent);

        // Check if we have exceeded time limit
        double current_time =
            (double)(std::clock() - this->start) / CLOCKS_PER_SEC;
        if (current_time >= time_limit) {
            if (screen > 0) {
                spdlog::warn("MDPIBT::win_pibt_funct: time limit exceeded. "
                             "curr time {}, time limit {}.",
                             current_time, time_limit);
            }
            return false;
        }
    }

    return true;
}

void MDPIBT::reserve_path(const Path& a_i_path, int a_i, int start_t) {
    this->curr_solution[a_i].insert(this->curr_solution[a_i].end(),
                                    a_i_path.begin() + 1, a_i_path.end());
    // Add path to reservation table
    this->rt.insertPath2CT(a_i_path, a_i);
}

void MDPIBT::release_path(const Path& a_i_path, int a_i, int start_t) {
    // Remove path from reservation table
    this->rt.removePathFromCT(a_i_path, a_i);

    // Remove a_i's path from the solution
    while (this->curr_solution[a_i].back().timestep > start_t) {
        this->curr_solution[a_i].pop_back();
    }
}

void MDPIBT::print_results() const {
    string algo_status;
    if (solution_found)  // solved
        algo_status = "Succeed";
    else
        algo_status = "Timeout";

    // Limit decimal places to 3
    spdlog::info("MDPIBT: {}, runtime: {:.3f}, remove dependency time: "
                 "{:.3f}, path generation time: {:.3f}",
                 algo_status, this->runtime, this->rm_depdency_time,
                 this->path_generation_time);
}

void MDPIBT::save_results(const std::string& fileName,
                              const std::string& instanceName) const {
    std::ofstream stats;
    stats.open(fileName, std::ios::app);
    stats << runtime << "," << solution_cost << "," << instanceName
          << std::endl;
    stats.close();
}

void MDPIBT::clear() {
    runtime = 0;
    rm_depdency_time = 0;
    path_generation_time = 0;
    // solution_found = false;
    solution_cost = -2;
    avg_path_length = -1;
    solution.clear();
    initial_constraints.clear();
    initial_rt.clear();
    rt.clear();
    safe_rt.clear();
    agent_queue.clear();
    ever_replanned_agents.clear();
}

void MDPIBT::remove_dependency(int root_agent, State start_state) {
    clock_t rm_start = std::clock();
    // Remember which agents are being invoked to remove dependency
    vector<int> affected_agents;

    // Remove dependency edges
    this->dep_graph.remove_dependency(root_agent, affected_agents);

    // For the affected agents:
    // 1. remove their curr paths from the solution, and add back their safe
    // paths to the reservation table
    for (int a_k : affected_agents) {
        this->release_path(this->curr_solution[a_k], a_k, start_state.timestep);
        this->rt.insertPath2CT(this->safe_solution[a_k], a_k);
    }
    // 2. convert incoming soft edges of affected agents to hard edges
    this->dep_graph.convert_dependency(affected_agents);

    // 3. remove them from the agent queue if they are not connected
    //    to any other agents by hard edges. Add them to the queue if they are
    //    connected to any other agents by hard edges.
    for (int a : affected_agents) {
        if (this->dep_graph.n_hard_parents(a) == 0) {
            this->agent_queue.erase(a);
        } else {
            this->agent_queue.push_back(a);
        }
        // Remove a from replanned agents, if it is there
        this->replanned_agents.erase(a);
    }

    if (screen > 1) {
        spdlog::info("Removed dependency rooted at agent {}. Affected agents: "
                     "{}",
                     root_agent,
                     fmt::format("{}", fmt::join(affected_agents, ", ")));
    }

    this->rm_depdency_time +=
        (std::clock() - rm_start) / (double)CLOCKS_PER_SEC;
}

void MDPIBT::update_safe_paths() {
    if (screen > 1) {
        spdlog::info(
            "Updating safe paths for {}.",
            fmt::format("{}", fmt::join(this->replanned_agents, ", ")));
    }
    for (int a : this->replanned_agents) {
        // Remove old safe path from safe reservation table
        this->safe_rt.removePathFromCT(this->safe_solution[a], a);

        // Update safe solution
        this->safe_rt.insertPath2CT(this->curr_solution[a], a);

        // Update safe solution path
        this->safe_solution[a] = this->curr_solution[a];

        // Reset curr path of the agent.
        this->curr_solution[a] = Path(1, this->starts[a]);
    }

    // Remove all edges from the dependency graph
    if (screen > 1) {
        spdlog::info("Clearing all edges from the dependency graph.");
    }
    this->dep_graph.remove_all_edges();

    if (screen > 1) {
        spdlog::info("Resetting all path indices in the dependency graph.");
    }
    // Reset all path indices
    this->dep_graph.reset_path_indices();
}

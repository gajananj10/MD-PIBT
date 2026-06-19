#include "EPIBT.h"

EPIBT::EPIBT(const BasicGraph& G, SingleAgentSolver& path_planner,
             int num_of_agents, int seed, int screen, bool consider_rotation,
             int window, int simulation_window, int pibt_window_size,
             int pibt_sim_window, int max_replan, string order_strategy_str,
             bool use_mdpibt_revisit_inc)
    : MAPFSolver(G, path_planner, num_of_agents, seed, screen,
                 consider_rotation, window, simulation_window),
      pibt_window_size(pibt_window_size),
      pibt_sim_window(pibt_sim_window),
      max_replan(max_replan),
      dep_graph(AgentDependencyGraph(G, seed, max_replan, 1, screen,
                                     "avoid_high_p_and_curr")),
      order_strategy(pibt_agent_sort_map.at(order_strategy_str)),
      use_mdpibt_revisit_inc(use_mdpibt_revisit_inc) {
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
    this->hit.resize(num_of_agents, 0);

    this->solution_found = false;
}

bool EPIBT::run(const vector<State>& starts,
                const vector<vector<Task>>& goal_locations, int time_limit,
                const vector<int>& waited_time,
                const vector<int>& elapsed_since_last_task) {
    // set timer
    this->start = std::clock();
    this->time_limit = time_limit;

    rt.num_of_agents = num_of_agents;
    rt.map_size = G.size();
    rt.k_robust = k_robust;
    rt.hold_endpoints = hold_endpoints;
    rt.use_cat = false;
    rt.prioritize_start = false;
    // rt.window = std::min(window, this->pibt_window_size);
    // rt.window = this->window;

    // For now we don't use the single agent planner. We might use it in future
    // versions. Keep these for now.
    // TODO: Appropriately set the window size
    // path_planner.window = window;
    // path_planner.prioritize_start = false;
    // path_planner.hold_endpoints = hold_endpoints;
    // path_planner.travel_times.clear();
    // path_planner.consider_task_wait = consider_task_wait;

    if (this->solution.size() == 0)
        this->solution.resize(num_of_agents);

    // Clear previous solutions, if any
    for (int i = 0; i < num_of_agents; i++) {
        this->solution[i].clear();
        this->solution[i] = Path(1, starts[i]);
    }

    // When we use SMART, we need to clear out inheritated solutions as we
    // disallow inheriting solutions over different runs because of execution
    // uncertainty.
    if (this->scenario == "SMART") {
        this->inherited_solution.clear();
        this->inherited_solution.resize(num_of_agents);
    } else {
        if (this->inherited_solution.size() == 0)
            this->inherited_solution.resize(num_of_agents);
    }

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
        this->rt.clear();
        this->rt.window = t + this->pibt_window_size;

        // Inherit safe paths from the previous pibt planning window.
        this->init_safe_paths(t);

        // Ensure that the safe solution is collision-free
        if (screen > 1 && !this->validate_solution(this->inherited_solution)) {
            spdlog::error("Inherited solution is invalid at timestep {}. ", t);
            exit(1);
        }

        // Print initial solution
        if (screen > 1) {
            spdlog::info("Initial solution:");
            this->print_solution(this->curr_solution);
        }

        // Reset the dependency graph
        clock_t path_gen_start = std::clock();
        bool reset_success = this->dep_graph.reset(
            this->curr_solution, this->goals_mem, this->pibt_window_size,
            this->start, this->time_limit);
        this->path_generation_time +=
            (double)(std::clock() - path_gen_start) / CLOCKS_PER_SEC;
        if (!reset_success) {
            this->solution_found = false;
            this->runtime =
                (double)(std::clock() - this->start) / CLOCKS_PER_SEC;
            if (screen > 0) {
                spdlog::warn("EPIBT: path generation exceeded time limit. "
                             "curr time {}, time limit {}.",
                             this->runtime, this->time_limit);
                this->print_results();
            }
            this->update_fallback_path();
            this->inherited_solution.clear();
            return false;
        }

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
                        goals_str += fmt::format(
                            "({},{}), ",
                            this->G.getRowCoordinate(goal.location),
                            this->G.getColCoordinate(goal.location));
                    }
                    spdlog::info("Start epibt for agent {} from location "
                                 "({},{}) at timestep {} with goals: {}",
                                 k, this->G.getRowCoordinate(start.location),
                                 this->G.getColCoordinate(start.location),
                                 start.timestep, goals_str);
                }
                // Remove k's path from rt
                this->release_path(this->curr_solution[k], k, t);

                // Plan for agent k
                bool success = epibt_funct(k, this->agents_priority[k]);

                // Planning failed. Revert to inherited path.
                if (!success) {
                    this->reserve_path(this->inherited_solution[k], k, t);
                    if (screen > 1) {
                        spdlog::info(
                            "Failed to plan for agent {} at timestep {}.", k,
                            t);
                    }
                }

                // Check if we have exceeded time limit
                double current_time =
                    (double)(std::clock() - this->start) / CLOCKS_PER_SEC;
                if (current_time >= time_limit) {
                    this->solution_found = false;
                    this->runtime = current_time;
                    if (screen > 0) {
                        spdlog::warn("EPIBT:run time limit exceeded. "
                                     "curr time {}, time limit {}.",
                                     current_time, time_limit);
                        this->print_results();
                    }
                    this->update_fallback_path();
                    this->inherited_solution.clear();
                    return false;
                }
            }
        }

        if (this->screen > 1) {
            spdlog::info("Finished planning for windowed timestep {} to {}.", t,
                         t + this->pibt_sim_window);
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
                State state = this->curr_solution[k][t_];

                // Check for any goals reached
                if (!this->goals_mem[k].empty() &&
                    state.location == this->goals_mem[k].begin()->location) {
                    this->goals_mem[k].erase(this->goals_mem[k].begin());
                    n_goals_reached++;
                }
            }
        }

        // Remember the new safe paths as the current solution.
        this->inherited_solution = this->curr_solution;

        // Incrementally construct the final solution by appending to the
        // current solution.
        for (int k = 0; k < num_of_agents; k++) {
            // Append the new path to the current solution
            this->solution[k].insert(
                this->solution[k].end(), this->curr_solution[k].begin() + 1,
                this->curr_solution[k].begin() + this->pibt_sim_window + 1);
        }

        // Update the starts for the next iteration
        for (int k = 0; k < num_of_agents; k++) {
            this->starts[k] = this->solution[k].back();
        }

        // Print the content of goal_mem:
        if (screen > 1) {
            spdlog::info("Goals memory after planning from {} to {}:", t,
                         t + this->pibt_sim_window);
            this->print_goals(this->goals_mem);
        }

        if (screen > 1) {
            spdlog::info("End planning from windowed timestep {} to {}. "
                         "Current solution:",
                         t, t + this->pibt_sim_window);
            // Print the current solution
            this->print_solution(this->curr_solution);

            spdlog::info("Current final solution:");
            this->print_solution(this->solution);
        }

        t += this->pibt_sim_window;
        this->solution_found = true;
    }

    this->solution_found = true;
    this->runtime = (double)(std::clock() - this->start) / CLOCKS_PER_SEC;
    if (this->screen > 0) {
        this->print_results();
    }
    return true;  // All goals are reached or window exceeded
}

// Inherit from the previous run if any.
// If there is no inherited solutions, set them to all waits.
void EPIBT::init_safe_paths(int start_t) {
    // We need a different `sim_window` to get the safe path depending on the
    // scenario. For SMART, we do not allow inheriting solutions over different
    // runs, so we only get the safe path for the current planning window. For
    // other scenarios, we allow inheriting solutions over different runs, so we
    // need to get the safe path for the entire simulation window to ensure
    // continuity of the safe path across different runs.
    int safe_path_sim_window = (this->scenario == "SMART")
                                   ? this->pibt_sim_window
                                   : this->simulation_window;
    if (this->screen > 1) {
        spdlog::info(
            "Initializing safe paths for the new EPIBT planning window.");
    }
    for (int i = 0; i < num_of_agents; i++) {
        if (this->inherited_solution[i].empty() || !this->solution_found) {
            if (screen > 1) {
                spdlog::info("EPIBT::run: No inherited solution for agent {}. "
                             "Initializing with all waits.",
                             i);
            }
            this->inherited_solution[i] = Path(1, this->starts[i]);
            for (int t = 0; t < this->pibt_window_size; t++) {
                this->inherited_solution[i].push_back(
                    this->inherited_solution[i].back().wait());
            }
        } else {
            if (screen > 1) {
                spdlog::info(
                    "EPIBT::run: Inheriting solution for agent {} from "
                    "previous run.",
                    i);
            }
            // Remove commited actions from previous run, and append waits
            for (int t = 0; t < safe_path_sim_window; t++) {
                if (this->inherited_solution[i].size() > 1)
                    this->inherited_solution[i].erase(
                        this->inherited_solution[i].begin());
            }

            // If there are no more actions left, there is a problem with
            // simulation window vs planning window
            if (this->inherited_solution[i].size() == 0) {
                spdlog::error(
                    "EPIBT::run: inherited solution of agent {} is empty "
                    "after removing commited actions. Please ensure that "
                    "the PIBT simulation window {} is smaller than or equal to "
                    "the PIBT planning window {}.",
                    i, safe_path_sim_window, this->pibt_window_size);
                exit(1);
            }

            // Append waits to the end to make up the window size
            while (this->inherited_solution[i].size() <
                   this->pibt_window_size + 1) {
                this->inherited_solution[i].push_back(
                    this->inherited_solution[i].back().wait());
            }
        }

        // We need to ensure the timestep is correct (i.e. from `t` to `t +
        // pibt_window_size`) for the inherited safe solution, as it will be
        // added to the reservation table and used for collision checking in
        // the current run.
        for (int dt = 0; dt < this->inherited_solution[i].size(); dt++) {
            this->inherited_solution[i][dt].timestep = start_t + dt;
        }

        // Reserve the inherited paths in rt. Note that in `rt`:
        this->rt.insertPath2CT(this->inherited_solution[i], i);

        // Set the initial solution to the inherited solution
        this->curr_solution[i] = this->inherited_solution[i];
    }
}

void EPIBT::update_fallback_path() {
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

bool EPIBT::epibt_funct(int a_i, int a_i_priority) {
    this->hit[a_i] = 1;
    this->dep_graph.increment_agent_n_attempt(a_i);
    // Get path for agent a_i
    const vector<Path>& a_i_paths = this->dep_graph.get_agent_all_paths(a_i);
    for (const Path& a_i_candidate_path : a_i_paths) {
        if (screen > 1) {
            // Print the candidate path
            spdlog::info("Agent {} trying candidate path:", a_i);
            this->print_path(a_i_candidate_path);
            cout << endl;
        }

        // Check overtime
        double current_time =
            (double)(std::clock() - this->start) / CLOCKS_PER_SEC;
        if (current_time >= time_limit) {
            if (screen > 1) {
                spdlog::warn("EPIBT::epibt_funct time limit exceeded. "
                             "curr time {}, time limit {}.",
                             current_time, time_limit);
            }
            this->hit[a_i] = 0;
            return false;
        }

        set<int> colliding_agents = this->get_used(a_i, a_i_candidate_path);
        // If no collisions, reserve and return true
        if (colliding_agents.empty()) {
            this->reserve_path(a_i_candidate_path, a_i, 0);
            this->hit[a_i] = 0;
            return true;
        }

        // Colliding with > 1 agents, try the next path.
        if (colliding_agents.size() > 1)
            continue;

        // Colliding with exactly 1 agent, but cannot resolve.
        int a_l = *colliding_agents.begin();
        if (screen > 1)
            spdlog::info("Agent {} collides with agent {}.", a_i, a_l);

        // Check if we can replan for a_l
        if (this->hit[a_l] == 1 ||
            this->dep_graph.get_agent_n_attempt(a_l) >= this->max_replan ||
            this->agents_priority[a_l] <= a_i_priority) {
            if (screen > 1) {
                spdlog::info("Cannot replan for agent {} due to hit[l]={}, "
                             "visited[l]={}, p[l]={} vs p={}.",
                             a_l, this->hit[a_l],
                             this->dep_graph.get_agent_n_attempt(a_l),
                             this->agents_priority[a_l], a_i_priority);
            }
            continue;
        }

        // Colliding with exactly 1 agent, try to resolve recursively.
        if (screen > 1) {
            spdlog::info("Trying to replan for agent {}.", a_l);
        }
        Path a_l_path = this->curr_solution[a_l];
        this->release_path(a_l_path, a_l, 0);
        this->reserve_path(a_i_candidate_path, a_i, 0);
        if (this->epibt_funct(a_l, a_i_priority)) {
            this->hit[a_i] = 0;
            return true;
        }
        // Failed, revert changes and try the next path.
        this->release_path(a_i_candidate_path, a_i, 0);
        this->reserve_path(a_l_path, a_l, 0);

        if (this->use_mdpibt_revisit_inc)
            this->dep_graph.increment_agent_n_attempt(a_i);
    }

    // None of the paths worked. Use the inherited path.
    this->hit[a_i] = 0;
    return false;
}

set<int> EPIBT::get_used(int a_i, const Path& a_i_path) {
    set<int> colliding_agents;
    colliding_agents = this->rt.getConstrainedAgents(a_i_path, a_i);
    return colliding_agents;
}

void EPIBT::reserve_path(const Path& a_i_path, int a_i, int start_t) {
    this->curr_solution[a_i] = a_i_path;

    // Add path to reservation table
    this->rt.insertPath2CT(a_i_path, a_i);
}

void EPIBT::release_path(const Path& a_i_path, int a_i, int start_t) {
    // Remove path from reservation table
    this->rt.removePathFromCT(a_i_path, a_i);

    // Remove a_i's path from the solution
    this->curr_solution[a_i] = Path();
}

void EPIBT::print_results() const {
    string algo_status;
    if (solution_found)  // solved
        algo_status = "Succeed";
    else
        algo_status = "Timeout";

    // Limit decimal places to 3
    spdlog::info("EPIBT: {}, runtime: {:.3f}, remove dependency time: "
                 "{:.3f}, path generation time: {:.3f}",
                 algo_status, this->runtime, this->rm_depdency_time,
                 this->path_generation_time);
}

void EPIBT::save_results(const std::string& fileName,
                         const std::string& instanceName) const {
    std::ofstream stats;
    stats.open(fileName, std::ios::app);
    stats << runtime << "," << solution_cost << "," << instanceName
          << std::endl;
    stats.close();
}

void EPIBT::clear() {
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

    // Reset hit
    for (int k = 0; k < num_of_agents; k++) {
        hit[k] = 0;
    }
}

#pragma once
#include <ctime>

#include "AgentDependencyGraph.h"
#include "IntDequeSet.h"
#include "MAPFSolver.h"
#include "SIPP.h"

class EPIBT : public MAPFSolver {
public:
    // Runs the algorithm until the problem is solved or time is exhausted
    bool run(
        const vector<State>& starts, const vector<vector<Task>>& goal_locations,
        int time_limit, const vector<int>& waited_time = vector<int>(),
        const vector<int>& elapsed_since_last_task = vector<int>()) override;

    string get_name() const override {
        return "EPIBT";
    }

    void save_results(const std::string& fileName,
                      const std::string& instanceName) const override;
    void save_search_tree(const std::string& fileName) const override {
        throw std::runtime_error("EPIBT::save_search_tree: Not implemented");
    }
    void save_constraints_in_goal_node(
        const std::string& fileName) const override {
        throw std::runtime_error(
            "EPIBT::save_constraints_in_goal_node: Not implemented");
    }
    void clear() override;

    // a_i: the agent to be planned in the first iteration of the main loop of
    // epibt_funct
    bool epibt_funct(int a_i, int a_i_priority);

    EPIBT(const BasicGraph& G, SingleAgentSolver& path_planner,
          int num_of_agents, int seed, int screen, bool consider_rotation,
          int window, int simulation_window, int pibt_window_size,
          int pibt_sim_window, int max_replan, string order_strategy_str,
          bool use_mdpibt_revisit_inc);
    ~EPIBT() {
    }

private:
    void print_results() const;
    void reserve_path(const Path& a_i_path, int a_i, int start_t);
    void release_path(const Path& a_i_path, int a_i, int start_t);
    void init_safe_paths(int start_t);

    // When the algorithm fails, we need to give each agent a fallback path to
    // be used by LRA (or other backup solvers).
    void update_fallback_path();

    // Check collisions between `a_i_path` and the current solutions.
    // Return set of agents that collide with `a_i_path`.
    set<int> get_used(int a_i, const Path& a_i_path);

    vector<double> tie_breakers;  // Tie breakers for each agent

    // The size of the planning window for MD-PIBT
    int pibt_window_size;

    // The size of sim window for MD-PIBT.
    int pibt_sim_window = 1;

    vector<vector<Task>> goals_mem;  // Memory of goals for each agent
    int n_goals_reached = 0;

    // Maximum number of replans allowed per agent
    int max_replan = 0;

    // Dependency graph
    AgentDependencyGraph dep_graph;

    // Order of agents. idx -> agent id
    vector<int> agents;

    // Priority order of agents. agent id -> priority order. Lower value means
    // higher priority. i.e. p[i] < p[j] means agent i has higher priority than
    // agent j.
    vector<int> agents_priority;

    // Inherited path of the agents. Initialized to all waits.
    vector<Path> inherited_solution;

    // Current solution. Updated after each iteration of the main loop of EPIBT.
    vector<Path> curr_solution;

    // Remember if each agent is `hit` during an EPIBT recursive call stack.
    vector<int> hit;

    // Order to sort agents
    PIBTAgentOrder order_strategy;

    // Whether to use MD-PIBT's logic of incrementing max attempt.
    // If true, increment the attempt count with the same logic as MD-PIBT
    bool use_mdpibt_revisit_inc = false;

    // Stats
    // Time taken to remove dependencies in the dependency graph. Used by
    // EPIBT
    double rm_depdency_time = 0;
    double path_generation_time = 0;

    // Timer start time
    clock_t start;
};

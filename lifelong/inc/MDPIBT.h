#pragma once
#include <ctime>

#include "AgentDependencyGraph.h"
#include "IntDequeSet.h"
#include "MAPFSolver.h"
#include "SIPP.h"

class MDPIBT : public MAPFSolver {
public:
    // Runs the algorithm until the problem is solved or time is exhausted
    bool run(
        const vector<State>& starts, const vector<vector<Task>>& goal_locations,
        int time_limit, const vector<int>& waited_time = vector<int>(),
        const vector<int>& elapsed_since_last_task = vector<int>()) override;

    string get_name() const override {
        return "MDPIBT";
    }

    void save_results(const std::string& fileName,
                      const std::string& instanceName) const override;
    void save_search_tree(const std::string& fileName) const override {
        throw std::runtime_error("MDPIBT::save_search_tree: Not implemented");
    }
    void save_constraints_in_goal_node(
        const std::string& fileName) const override {
        throw std::runtime_error(
            "MDPIBT::save_constraints_in_goal_node: Not implemented");
    }
    void clear() override;

    // a_i: the agent to be planned in the first iteration of the main loop of
    // win_pibt_funct
    bool win_pibt_funct(int a_i, int a_i_priority);

    MDPIBT(const BasicGraph& G, SingleAgentSolver& path_planner,
               int num_of_agents, int seed, int screen, bool consider_rotation,
               int window, int simulation_window, int pibt_window_size,
               int pibt_sim_window, int max_replan, int max_bump_agents,
               bool allow_replan_l2h, bool allow_multiple_hard_fail,
               bool add_soft_edges, string get_path_mode_str,
               string order_strategy_str, string SF_parent_selection_str,
               string HF_parent_selection_str);
    ~MDPIBT() {
    }

private:
    void print_results() const;
    void reserve_path(const Path& a_i_path, int a_i, int start_t);
    void release_path(const Path& a_i_path, int a_i, int start_t);
    void init_safe_paths(int start_t);

    // Remove dependency rooted at curre_agent
    void remove_dependency(int root_agent, State start_state);

    // Update the safe paths
    void update_safe_paths();

    // When the algorithm fails, we need to give each agent a fallback path to
    // be used by LRA (or other backup solvers).
    void update_fallback_path();

    vector<double> tie_breakers;  // Tie breakers for each agent

    // The size of the planning window for MD-PIBT
    int pibt_window_size;

    // The size of sim window for MD-PIBT.
    int pibt_sim_window = 1;

    vector<vector<Task>> goals_mem;  // Memory of goals for each agent
    int n_goals_reached = 0;

    // [t, loc] -> agent id, where and when agents are currently occupying
    // vector<vector<int>> curr_occupied;

    // Maximum number of replans allowed per agent
    int max_replan = 0;

    // Allow low priority agents to ask parent agents to replan.
    // False to turn on EPIBT behavior.
    bool allow_replan_l2h = true;

    // Whether to allow multiple hard failures
    // True to turn on EPIBT behavior.
    bool allow_multiple_hard_fail = false;

    // Whether to add soft edges in the dependency graph
    // False to turn on EPIBT behavior.
    bool add_soft_edges = true;

    // Agent queue
    IntDequeSet agent_queue;

    // Dependency graph
    AgentDependencyGraph dep_graph;

    // Safe path of the agents. Initialized to all waits.
    vector<Path> safe_solution;

    // Current solution. Updated after each iteration of the main loop of
    // MD-PIBT.
    vector<Path> curr_solution;

    // Order of agents. idx -> agent id
    vector<int> agents;

    // Priority order of agents. agent id -> priority order. Lower value means
    // higher priority. i.e. p[i] < p[j] means agent i has higher priority than
    // agent j.
    vector<int> agents_priority;

    // The set of agents that have replanned in the current iteration of 
    // MD-PIBT.
    set<int> replanned_agents;

    // All agents that have successfully replanned at least once
    set<int> ever_replanned_agents;

    set<int> hard_failed_agents;

    // Stats
    // Time taken to remove dependencies in the dependency graph. Used by
    // MDPIBT
    double rm_depdency_time = 0;
    double path_generation_time = 0;

    // Timer start time
    clock_t start;

    // A reservation table that keeps track of the safe paths
    ReservationTable safe_rt;

    // Order to sort agents
    PIBTAgentOrder order_strategy;

    // Parent selection strategy at the time of planning failure.
    // We need two different strategies because parent selections happen both
    // when we do and do not run out of max replan.
    // SF: Soft Fail, when we have not run out of max replan
    // HF: Hard Fail, when we have run out of max replan
    WinPIBTParentSelection SF_parent_selection;
    WinPIBTParentSelection HF_parent_selection;
};

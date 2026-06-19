#pragma once
#include <ctime>

#include "PBSNode.h"
#include "SIPP.h"
#include "Task.h"

// Base class for MAPF solvers
class MAPFSolver {
public:
    int k_robust;
    int window;             // planning window
    int simulation_window;  // simulation window
    bool hold_endpoints;
    bool consider_task_wait = false;
    bool consider_rotation = false;
    string scenario;

    double runtime;
    double single_agent_runtime = 0;  // Runtime of the single agent planner
    int n_max_replan_exceeded = 0;

    int screen;
    int seed;
    mt19937 gen;

    bool solution_found;
    double solution_cost;
    double avg_path_length;
    double min_sum_of_costs;
    vector<Path> solution;

    // initial data
    ReservationTable initial_rt;
    vector<Path> initial_paths;
    // <agent, location, timestep>:
    // only this agent can stay in this location before this timestep.
    list<tuple<int, int, int>> initial_constraints;
    // the paths that all agents try to avoid
    list<const Path*> initial_soft_path_constraints;
    unordered_map<int, double> travel_times;

    SingleAgentSolver& path_planner;
    // Runs the algorithm until the problem is solved or time is exhausted
    virtual bool run(
        const vector<State>& starts,
        // an ordered list of tuple of <location, release time, wait time>
        const vector<vector<Task>>& goal_locations, int time_limit,
        // The number of timesteps each agent has waited. Used if considering
        // tasking wait time
        const vector<int>& waited_time = vector<int>(),
        // The number of timesteps elapsed since lastly finishing a task.
        const vector<int>& elapsed_since_last_task = vector<int>()) = 0;

    MAPFSolver(const BasicGraph& G, SingleAgentSolver& path_planner,
               int num_of_agents, int seed, int screen, bool consider_rotation,
               int window, int simulation_window);
    ~MAPFSolver();

    // Save results
    virtual void save_results(const std::string& fileName,
                              const std::string& instanceName) const = 0;
    virtual void save_search_tree(const std::string& fileName) const = 0;
    virtual void save_constraints_in_goal_node(
        const std::string& fileName) const = 0;
    virtual void clear() = 0;

    virtual string get_name() const = 0;

    const BasicGraph& G;
    vector<State> starts;
    vector<vector<Task>> goal_locations;
    int num_of_agents;
    int time_limit;

    // validate
    bool validate_solution();
    bool validate_solution(const vector<Path>& sol) const;
    void print_solution(const vector<Path>& solution);
    void print_path(const Path& path);
    void print_goals(const vector<vector<Task>>& goal_locations);

protected:
    vector<vector<bool>> cat;  // conflict avoidance table
    vector<unordered_set<pair<int, int>>> constraint_table;
    ReservationTable rt;
};

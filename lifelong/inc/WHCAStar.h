#pragma once
#include <ctime>

#include "MAPFSolver.h"
#include "SIPP.h"

// WHCA* with random restart
class WHCAStar : public MAPFSolver {
public:
    uint64_t num_expanded;
    uint64_t num_generated;
    uint64_t num_restarts;

    ReservationTable initial_rt;

    vector<Path> initial_solution;

    // Runs the algorithm until the problem is solved or time is exhausted
    bool run(
        const vector<State>& starts,
        const vector<vector<Task> >& goal_locations, int time_limit,
        const vector<int>& waited_time = vector<int>(),
        const vector<int>& elapsed_since_last_task = vector<int>()) override;

    string get_name() const override {
        return "WHCA";
    }

    void save_results(const std::string& fileName,
                      const std::string& instanceName) const override;
    void save_search_tree(const std::string& fileName) const override {
    }
    void save_constraints_in_goal_node(
        const std::string& fileName) const override {
    }
    void clear() override;

    WHCAStar(const BasicGraph& G, SingleAgentSolver& path_planner,
             int num_of_agents, int seed, int screen, bool consider_rotation,
             int window, int simulation_window, int n_iter_limit);
    ~WHCAStar() {
    }

private:
    int n_iter_limit;  // number of iterations for WHCA*
    void print_results() const;
};

#include "SingleAgentSolver.h"

double SingleAgentSolver::compute_h_value(
    const BasicGraph& G, State curr, int goal_id,
    const vector<Task>& goal_location) const {
    int goal_loc = goal_location[goal_id].location;
    double h = G.get_heuristic(goal_loc, curr.location, curr.orientation);
    goal_id++;
    while (goal_id < (int)goal_location.size()) {
        h += G.get_heuristic(goal_location[goal_id].location,
                             goal_location[goal_id - 1].location,
                             goal_location[goal_id - 1].orientation);
        goal_id++;
    }
    return h;
}

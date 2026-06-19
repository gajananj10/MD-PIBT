#include "MAPFSolver.h"

#include <ctime>
#include <iostream>

#include "PathTable.h"

MAPFSolver::MAPFSolver(const BasicGraph& G, SingleAgentSolver& path_planner,
                       int num_of_agents, int seed, int screen,
                       bool consider_rotation, int window,
                       int simulation_window)
    : solution_found(false),
      solution_cost(-2),
      avg_path_length(-1),
      G(G),
      path_planner(path_planner),
      initial_rt(G),
      rt(G),
      num_of_agents(num_of_agents),
      seed(seed),
      screen(screen),
      consider_rotation(consider_rotation),
      window(window),
      simulation_window(simulation_window) {
    this->gen = mt19937(seed);
}

MAPFSolver::~MAPFSolver() {
}

bool MAPFSolver::validate_solution() {
    // Check whether the paths are feasible.
    double soc = 0;
    for (int a1 = 0; a1 < num_of_agents; a1++) {
        for (int a2 = a1 + 1; a2 < num_of_agents; a2++) {
            size_t min_path_length = this->simulation_window;
            for (size_t timestep = 0; timestep < min_path_length; timestep++) {
                int loc1 = this->solution[a1][timestep].location;
                int loc2 = this->solution[a2][timestep].location;
                if (loc1 == loc2) {
                    spdlog::error(
                        "Agents {} and {} collides at ({},{}) at timestep {}",
                        a1, a2, this->G.getRowCoordinate(loc1),
                        this->G.getColCoordinate(loc1), timestep);
                    return false;
                } else if (timestep < min_path_length - 1 &&
                           loc1 == this->solution[a2][timestep + 1].location &&
                           loc2 == this->solution[a1][timestep + 1].location) {
                    spdlog::error(
                        "Agents {} and {} collides at ({},{})->({},{}) at "
                        "timestep {}",
                        a1, a2, this->G.getRowCoordinate(loc1),
                        this->G.getColCoordinate(loc1),
                        this->G.getRowCoordinate(loc2),
                        this->G.getColCoordinate(loc2), timestep);
                    return false;
                }
            }

            // Don't need target conflict as the agents will disappear at goal.
            // if (this->solution[a1]->size() !=
            // this->solution[a2]->size())
            // {
            // 	int a1_ = this->solution[a1]->size() <
            // this->solution[a2]->size() ? a1 : a2; 	int a2_ =
            // this->solution[a1]->size() <
            // this->solution[a2]->size() ? a2 : a1; 	int loc1 =
            // this->solution[a1_]->back().location; 	for (size_t
            // timestep = min_path_length; timestep <
            // this->solution[a2_]->size(); timestep++)
            // 	{
            // 		int loc2 =
            // this->solution[a2_][timestep).location; 		if (loc1
            // == loc2)
            // 		{
            // 			cout << "Agents " << a1 << " and " << a2 << "
            // collides at
            // "
            // << loc1 << " at timestep " << timestep << endl;
            // return false; // It's at least a semi conflict
            // 		}
            // 	}
            // }
        }
    }
    return true;
}

void MAPFSolver::print_solution(const vector<Path>& solution) {
    for (int i = 0; i < num_of_agents; i++) {
        cout << "Agent " << i << ": ";
        this->print_path(solution[i]);
        // for (const auto& state : solution[i]) {
        //     cout << "t=" << state.timestep << ",loc=("
        //          << this->G.getRowCoordinate(state.location) << ","
        //          << this->G.getColCoordinate(state.location) << ")"
        //          << ",ori=" << state.orientation << " -> ";
        // }
        cout << endl;
    }
}

void MAPFSolver::print_path(const Path& path) {
    for (const auto& state : path) {
        cout << "t=" << state.timestep << ",loc=("
             << this->G.getRowCoordinate(state.location) << ","
             << this->G.getColCoordinate(state.location) << ")"
             << ",ori=" << state.orientation << " -> ";
    }
}

void MAPFSolver::print_goals(const vector<vector<Task>>& goal_locations) {
    for (int i = 0; i < num_of_agents; i++) {
        cout << "Agent " << i << " goals: ";
        for (const auto& task : goal_locations[i]) {
            cout << "(" << this->G.getRowCoordinate(task.location) << ","
                 << this->G.getColCoordinate(task.location) << "), ";
        }
        cout << endl;
    }
}


bool MAPFSolver::validate_solution(const vector<Path>& sol) const {
    // Check whether the paths are feasible.
    double soc = 0;
    for (int a1 = 0; a1 < num_of_agents; a1++) {
        for (int a2 = a1 + 1; a2 < num_of_agents; a2++) {
            size_t min_path_length = min(sol[a1].size(), sol[a2].size());
            for (size_t timestep = 0; timestep < min_path_length; timestep++) {
                int loc1 = sol[a1][timestep].location;
                int loc2 = sol[a2][timestep].location;
                if (loc1 == loc2) {
                    spdlog::error(
                        "Agents {} and {} collides at ({},{}) at timestep {}",
                        a1, a2, this->G.getRowCoordinate(loc1),
                        this->G.getColCoordinate(loc1), timestep);
                    return false;
                } else if (timestep < min_path_length - 1 &&
                           loc1 == sol[a2][timestep + 1].location &&
                           loc2 == sol[a1][timestep + 1].location) {
                    spdlog::error(
                        "Agents {} and {} collides at ({},{})->({},{}) at "
                        "timestep {}",
                        a1, a2, this->G.getRowCoordinate(loc1),
                        this->G.getColCoordinate(loc1),
                        this->G.getRowCoordinate(loc2),
                        this->G.getColCoordinate(loc2), timestep);
                    return false;
                }
            }
        }
    }
    return true;
}

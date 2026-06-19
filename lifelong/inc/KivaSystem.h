#pragma once
#include "BasicSystem.h"
#include "KivaGraph.h"

class KivaSystem :
	public BasicSystem
{
public:
	KivaSystem(KivaGrid& G, MAPFSolver& solver);
	~KivaSystem();

	json simulate(int simulation_time);
	json summarizeResult();

private:
	KivaGrid& G;
	unordered_set<int> held_endpoints;
	std::vector<string> next_goal_type;

	void initialize();
	void initialize_start_locations();
	void initialize_goal_locations();
	void update_goal_locations(int t);
	int gen_next_goal(int agent_id, bool repeat_last_goal=false);
    int sample_workstation();
	int sample_endpoints();
    int sample_free_location();
	void update_start_locations(int t);
    tuple<vector<double>, double, double> edge_pair_usage_mean_std(
        vector<vector<double>> &edge_usage);
    tuple<vector<vector<vector<double>>>, vector<vector<double>>> convert_edge_usage(vector<vector<double>> &edge_usage);

    // Used for workstation sampling
    discrete_distribution<int> workstation_dist;
	discrete_distribution<int> endpoints_dist;
    discrete_distribution<int> free_locations_dist;
    mt19937 gen;
};


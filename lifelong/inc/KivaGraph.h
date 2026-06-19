#pragma once
#include <random>

#include "BasicGraph.h"

class KivaGrid : public BasicGraph {
public:
    vector<int> endpoints;
    vector<int> agent_home_locations;
    vector<int> workstations;
    // All free locations
    vector<int> free_locations;
    // Free locations that can be sampled as task goals.
    vector<int> task_free_locations;
    vector<double> workstation_weights;
    vector<double> endpoints_weights;
    vector<double> free_locations_weights;

    // Dummy function to get around inheritance issue
    bool load_map(string fname) override {
        throw std::runtime_error(
            "Use load_map with weight parameters for KivaGrid.");
    }
    bool load_map(string fname, double left_w_weight, double right_w_weight);
    bool load_map_from_jsonstr(std::string json_str, double left_w_weight,
                               double right_w_weight) override;
    void preprocessing(bool consider_rotation,
                       std::string log_dir) override;  // compute heuristics
    void update_map_weights(std::vector<double>& new_weights);
    double get_avg_task_len() const;
    int get_n_valid_edges() const;

    void initialize_endpoints_weights() {
        this->endpoints_weights.clear();
        this->endpoints_weights.resize(this->endpoints.size(), 1.0);
    }
    void initialize_free_locations_weights() {
        this->free_locations_weights.clear();
        this->free_locations_weights.resize(this->task_free_locations.size(),
                                            1.0);
    }
    TaskType get_task_type() const {
        return this->task_type;
    }

private:
    // bool r_mode; // Robot start location is 'r'
    // bool w_mode; // Added workstation 'w' to the map and removed 'r'. Robot
    //              // will start from endpoints ('e'), and robots' tasks will
    //              // then alternate between endpoints and workstations.
    //              // Under 'w' mode, 'r' must be removed, and vice versa

    TaskType task_type = TaskType::WORKSTATION_TO_ENDPOINT;

    // Number of valid edges.
    int n_valid_edges = -1;

    // Number of valid vertices
    int n_valid_vertices = -1;

    bool load_weighted_map(string fname);
    bool load_unweighted_map(string fname, double left_w_weight,
                             double right_w_weight);
    bool load_unweighted_map_from_json(json G_json, double left_w_weight,
                                       double right_w_weight);
    bool load_weighted_map_from_json(json G_json, double left_w_weight,
                                     double right_w_weight);
    void infer_sim_mode_from_map(json G_json);
};

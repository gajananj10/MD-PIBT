#include "KivaGraph.h"

#include <boost/filesystem.hpp>
#include <boost/tokenizer.hpp>
#include <chrono>
#include <fstream>
#include <random>
#include <sstream>

#include "StateTimeAStar.h"

namespace fs = boost::filesystem;

int KivaGrid::get_n_valid_edges() const {
    return this->n_valid_edges;
}

bool KivaGrid::load_map_from_jsonstr(std::string G_json_str,
                                     double left_w_weight,
                                     double right_w_weight) {
    json G_json = json::parse(G_json_str);
    if (G_json["weight"])
        return load_weighted_map_from_json(G_json, left_w_weight,
                                           right_w_weight);
    else
        return load_unweighted_map_from_json(G_json, left_w_weight,
                                             right_w_weight);
}

/**
 * Infer simulation mode (r or w) from map layout.
 */
void KivaGrid::infer_sim_mode_from_map(json G_json) {
    std::string line;
    for (int i = 0; i < this->rows; i++) {
        line = G_json["layout"][i];
        for (int j = 0; j < this->cols; j++) {
            if (line[j] == 'r') {
                this->task_type = TaskType::ENDPOINT_TO_ENDPOINT;
                return;
            } else if (line[j] == 'w') {
                this->task_type = TaskType::WORKSTATION_TO_ENDPOINT;
                return;
            }
        }
    }

    // If neither 'r' nor 'w' is found, set to FREE_TO_FREE
    this->task_type = TaskType::FREE_TO_FREE;
}

bool KivaGrid::load_unweighted_map_from_json(json G_json, double left_w_weight,
                                             double right_w_weight) {
    std::cout << "*** Loading map ***" << std::endl;
    clock_t t = std::clock();

    // Read in n_row, n_col, n_agent_loc, maxtime
    this->rows = G_json["n_row"];
    this->cols = G_json["n_col"];
    int num_endpoints, agent_num, maxtime;
    num_endpoints = G_json["n_endpoint"];
    agent_num = G_json["n_agent_loc"];
    maxtime = G_json["maxtime"];
    this->move[0] = 1;      // right
    this->move[1] = -cols;  // up
    this->move[2] = -1;     // left
    this->move[3] = cols;   // down
    this->map_name = G_json["name"];

    this->infer_sim_mode_from_map(G_json);
    spdlog::info("Task type: {}", task_type_names.at(this->task_type));

    this->types.resize(this->rows * this->cols);
    this->weights.clear();
    this->weights.resize(this->rows * this->cols);
    std::string line;

    for (int i = 0; i < this->rows; i++) {
        // getline(myfile, line);
        line = G_json["layout"][i];
        for (int j = 0; j < this->cols; j++) {
            int id = this->cols * i + j;
            this->weights[id].clear();
            this->weights[id].resize(5, WEIGHT_MAX);

            // All non-obstacle locations are free locations
            if (line[j] != '@' && line[j] != 'T') {
                this->free_locations.push_back(id);
                if (this->task_type == TaskType::FREE_TO_FREE) {
                    this->agent_home_locations.push_back(id);
                }
            }

            if (line[j] == '@')  // obstacle
            {
                this->types[id] = "Obstacle";
            } else if (line[j] == 'e')  // endpoint
            {
                this->types[id] = "Endpoint";
                this->weights[id][4] = 1;
                this->endpoints.push_back(id);
                // Under w mode, endpoints are start locations
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
                    this->agent_home_locations.push_back(id);
                }
            }
            // Only applies to r mode
            // robot rest point
            else if (line[j] == 'r' &&
                     this->task_type == TaskType::ENDPOINT_TO_ENDPOINT) {
                this->types[id] = "Home";
                this->weights[id][4] = 1;
                this->agent_home_locations.push_back(id);
            }
            // Only applies to w mode
            // workstation
            else if (line[j] == 'w' &&
                     this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
                this->types[id] = "Workstation";
                this->weights[id][4] = 1;
                this->workstations.push_back(id);

                // Add weights to workstations s.t. one side of the
                // workstations are more "popular" than the other
                if (j == 0) {
                    this->workstation_weights.push_back(left_w_weight);
                } else {
                    this->workstation_weights.push_back(right_w_weight);
                }

                // Under w mode, and with RHCR, agents can start from
                // anywhere except for obstacles.
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT &&
                    !this->useDummyPaths && !this->hold_endpoints) {
                    this->agent_home_locations.push_back(id);
                }
            } else {
                this->types[id] = "Travel";
                this->weights[id][4] = 1;

                // Under w mode, and with RHCR, agents can start from
                // anywhere except for obstacles.
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT &&
                    !this->useDummyPaths && !this->hold_endpoints) {
                    this->agent_home_locations.push_back(id);
                }
            }
        }
    }

    // Initialize weights.
    this->initialize_endpoints_weights();

    int valid_edges = 0;
    int valid_vertices = 0;
    // Set the edge weights. Here we assume the graph is undirected, setting
    // all valid edges to have weight of 1. Later we copy over the given
    // weights in the json file.
    for (int i = 0; i < this->cols * this->rows; i++) {
        if (this->types[i] == "Obstacle") {
            continue;
        }
        valid_vertices += 1;
        for (int dir = 0; dir < 4; dir++) {
            if (0 <= i + this->move[dir] &&
                i + this->move[dir] < this->cols * this->rows &&
                get_Manhattan_distance(i, i + this->move[dir]) <= 1 &&
                this->types[i + this->move[dir]] != "Obstacle") {
                valid_edges += 1;
                this->weights[i][dir] = 1;
            } else
                this->weights[i][dir] = WEIGHT_MAX;
        }
    }
    this->n_valid_edges = valid_edges;
    this->n_valid_vertices = valid_vertices;

    double runtime = (std::clock() - t) / CLOCKS_PER_SEC;
    std::cout << "Map size: " << this->rows << "x" << this->cols << " with ";

    if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
        std::cout << this->endpoints.size() << " endpoints (home stations) and "
                  << this->workstations.size() << " workstations." << endl;
    } else if (this->task_type == TaskType::ENDPOINT_TO_ENDPOINT) {
        std::cout << this->endpoints.size() << " endpoints and "
                  << this->agent_home_locations.size() << " home stations."
                  << std::endl;
    } else if (this->task_type == TaskType::FREE_TO_FREE) {
        std::cout << this->free_locations.size() << " free locations."
                  << std::endl;
    }
    std::cout << "Done! (" << runtime << " s)" << std::endl;
    return true;
}

void KivaGrid::update_map_weights(std::vector<double>& new_weights) {
    // Read in weights
    // G_json["weights_matrix"] of length rows * cols * 5, where each 5 entry
    // contains the weights of `right`, `down`, `left`, `up`, `wait` in order.
    // The costs of CR and CCR while considering rotation is the same as wait.
    // Note that this order is different from the order in this->move, which is
    // `right`, `up`, `left`, `down`.
    if (this->weights.size() != this->rows * this->cols) {
        std::cout << "error weights size! weights size should be "
                  << this->rows * this->cols
                  << ", but actual =" << this->weights.size() << std::endl;
        exit(-1);
    }

    for (int i = 0; i < this->rows * this->cols; i++) {
        // Check size of weights
        if (this->weights[i].size() != 5) {
            std::cout << "error weights size at id [" << i
                      << "]! weights size should be 5"
                      << ", but actual =" << this->weights[i].size()
                      << std::endl;
            exit(-1);
        }

        // Skip if current vertex is an obstacle
        if (this->types[i] == "Obstacle") {
            continue;
        }

        // Idxs
        int idx = 5 * i;

        // Wait cost
        this->weights[i][4] = new_weights[idx + 4];

        double curr_weight;  // Current weight

        // Right edge
        curr_weight = new_weights[idx];
        if (curr_weight == -1) {
            this->weights[i][0] = WEIGHT_MAX;
        } else {
            this->weights[i][0] = curr_weight;
        }

        // Down edge
        curr_weight = new_weights[idx + 1];
        if (curr_weight == -1) {
            this->weights[i][3] = WEIGHT_MAX;
        } else {
            this->weights[i][3] = curr_weight;
        }

        // Left edge
        curr_weight = new_weights[idx + 2];
        if (curr_weight == -1) {
            this->weights[i][2] = WEIGHT_MAX;
        } else {
            this->weights[i][2] = curr_weight;
        }

        // Up edge
        curr_weight = new_weights[idx + 3];
        if (curr_weight == -1) {
            this->weights[i][1] = WEIGHT_MAX;
        } else {
            this->weights[i][1] = curr_weight;
        }
    }
}

bool KivaGrid::load_weighted_map_from_json(json G_json, double left_w_weight,
                                           double right_w_weight) {
    // Use load_unweighted_map_from_json to read in everything except for edge
    // weights and wait costs (technically the weights will be initialized to
    // 1). Then set the edge weights those that are given in the map json file.
    load_unweighted_map_from_json(G_json, left_w_weight, right_w_weight);

    // Read in weights, if any
    if (G_json.contains("weights_matrix")) {
        vector<double> new_weights = G_json["weights_matrix"];
        this->update_map_weights(new_weights);
    }

    cout << "# valid vertices + # valid edges = " << this->n_valid_vertices
         << " + " << this->n_valid_edges << " = "
         << this->n_valid_vertices + this->n_valid_edges << endl;
    // assert(j == new_weights.size());
    return true;
}

bool KivaGrid::load_map(std::string fname, double left_w_weight,
                        double right_w_weight) {
    std::size_t pos = fname.rfind('.');  // position of the file extension
    auto ext_name =
        fname.substr(pos, fname.size());  // get the name without extension
    if (ext_name == ".grid")
        return load_weighted_map(fname);
    else if (ext_name == ".map")
        return load_unweighted_map(fname, left_w_weight, right_w_weight);
    else {
        std::cout << "Map file name should end with either .grid or .map. "
                  << std::endl;
        return false;
    }
}

bool KivaGrid::load_weighted_map(std::string fname) {
    std::string line;
    std::ifstream myfile((fname).c_str());
    if (!myfile.is_open()) {
        std::cout << "Map file " << fname << " does not exist. " << std::endl;
        return false;
    }

    std::cout << "*** Loading map ***" << std::endl;
    clock_t t = std::clock();
    std::size_t pos = fname.rfind('.');  // position of the file extension
    map_name = fname.substr(0, pos);     // get the name without extension
    getline(myfile, line);               // skip the words "grid size"
    getline(myfile, line);
    boost::char_separator<char> sep(",");
    boost::tokenizer<boost::char_separator<char>> tok(line, sep);
    boost::tokenizer<boost::char_separator<char>>::iterator beg = tok.begin();
    this->rows = atoi((*beg).c_str());  // read number of cols
    beg++;
    this->cols = atoi((*beg).c_str());  // read number of rows
    move[0] = 1;
    move[1] = -cols;
    move[2] = -1;
    move[3] = cols;

    getline(myfile, line);  // skip the headers

    // read tyeps and edge weights
    this->types.resize(rows * cols);
    this->weights.resize(rows * cols);
    int valid_edges = 0;
    int valid_vertices = 0;
    for (int i = 0; i < rows * cols; i++) {
        getline(myfile, line);
        boost::tokenizer<boost::char_separator<char>> tok(line, sep);
        beg = tok.begin();
        beg++;                                       // skip id
        this->types[i] = std::string(beg->c_str());  // read type
        beg++;
        if (types[i] == "Home") {
            valid_vertices += 1;
            this->agent_home_locations.push_back(i);
        } else if (types[i] == "Endpoint") {
            valid_vertices += 1;
            this->endpoints.push_back(i);
        }
        beg++;  // skip x
        beg++;  // skip y
        weights[i].resize(5);
        for (int j = 0; j < 5; j++)  // read edge weights
        {
            if (std::string(beg->c_str()) == "inf")
                weights[i][j] = WEIGHT_MAX;
            else {
                valid_edges += 1;
                weights[i][j] = std::stod(beg->c_str());
            }
            beg++;
        }
    }
    this->n_valid_edges = valid_edges;
    this->n_valid_vertices = valid_vertices;

    myfile.close();
    double runtime = (std::clock() - t) / CLOCKS_PER_SEC;
    std::cout << "Map size: " << rows << "x" << cols << " with ";
    cout << endpoints.size() << " endpoints and " << agent_home_locations.size()
         << " home stations." << std::endl;
    std::cout << "Done! (" << runtime << " s)" << std::endl;
    return true;
}

// load map
bool KivaGrid::load_unweighted_map(std::string fname, double left_w_weight,
                                   double right_w_weight) {
    std::string line;
    std::ifstream myfile((fname).c_str());
    if (!myfile.is_open()) {
        std::cout << "Map file " << fname << " does not exist. " << std::endl;
        return false;
    }

    std::cout << "*** Loading map ***" << std::endl;
    clock_t t = std::clock();
    std::size_t pos = fname.rfind('.');  // position of the file extension
    map_name = fname.substr(0, pos);     // get the name without extension
    getline(myfile, line);

    boost::char_separator<char> sep(",");
    boost::tokenizer<boost::char_separator<char>> tok(line, sep);
    boost::tokenizer<boost::char_separator<char>>::iterator beg = tok.begin();
    rows = atoi((*beg).c_str());  // read number of rows
    beg++;
    cols = atoi((*beg).c_str());  // read number of cols
    move[0] = 1;
    move[1] = -cols;
    move[2] = -1;
    move[3] = cols;

    std::stringstream ss;
    getline(myfile, line);
    ss << line;
    int num_endpoints;
    ss >> num_endpoints;

    int agent_num;
    ss.clear();
    getline(myfile, line);
    ss << line;
    ss >> agent_num;

    ss.clear();
    getline(myfile, line);
    ss << line;
    int maxtime;
    ss >> maxtime;

    // this->agents.resize(agent_num);
    // endpoints.resize(num_endpoints + agent_num);
    types.resize(rows * cols);
    weights.resize(rows * cols);
    // DeliverGoal.resize(row*col, false);
    //  read map
    // int ep = 0, ag = 0;

    this->task_type = TaskType::WORKSTATION_TO_ENDPOINT;
    for (int i = 0; i < rows; i++) {
        getline(myfile, line);
        for (int j = 0; j < cols; j++) {
            int id = cols * i + j;
            weights[id].resize(5, WEIGHT_MAX);

            // All non-obstacle locations are free locations
            if (line[j] != '@' && line[j] != 'T') {
                this->free_locations.push_back(id);
                if (this->task_type == TaskType::FREE_TO_FREE) {
                    this->agent_home_locations.push_back(id);
                }
            }

            if (line[j] == '@')  // obstacle
            {
                types[id] = "Obstacle";
            } else if (line[j] == 'e')  // endpoint
            {
                types[id] = "Endpoint";
                weights[id][4] = 1;
                endpoints.push_back(id);
                // Under w mode, endpoints are start locations
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT)
                    this->agent_home_locations.push_back(id);
            }
            // Only applies to r mode
            // robot rest point
            else if (line[j] == 'r' &&
                     this->task_type == TaskType::ENDPOINT_TO_ENDPOINT) {
                this->types[id] = "Home";
                this->weights[id][4] = 1;
                this->agent_home_locations.push_back(id);
            }
            // Only applies to w mode
            // workstation
            else if (line[j] == 'w' &&
                     this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
                this->types[id] = "Workstation";
                this->weights[id][4] = 1;
                this->workstations.push_back(id);

                // Add weights to workstations s.t. one side of the
                // workstations are more "popular" than the other
                if (j == 0) {
                    this->workstation_weights.push_back(left_w_weight);
                } else {
                    this->workstation_weights.push_back(right_w_weight);
                }

                // Under w mode, and with RHCR, agents can start from
                // anywhere except for obstacles.
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT &&
                    !this->useDummyPaths && !this->hold_endpoints) {
                    this->agent_home_locations.push_back(id);
                }
            } else {
                types[id] = "Travel";
                weights[id][4] = 1;

                // Under w mode, and with RHCR, agents can start from
                // anywhere except for obstacles.
                if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT &&
                    !this->useDummyPaths && !this->hold_endpoints) {
                    this->agent_home_locations.push_back(id);
                }
            }
        }
    }

    this->initialize_endpoints_weights();
    this->initialize_free_locations_weights();

    int valid_edges = 0;
    int valid_vertices = 0;
    for (int i = 0; i < cols * rows; i++) {
        if (types[i] == "Obstacle") {
            continue;
        }
        valid_vertices += 1;
        for (int dir = 0; dir < 4; dir++) {
            if (0 <= i + move[dir] && i + move[dir] < cols * rows &&
                get_Manhattan_distance(i, i + move[dir]) <= 1 &&
                types[i + move[dir]] != "Obstacle") {
                valid_edges += 1;
                weights[i][dir] = 1;
            } else
                weights[i][dir] = WEIGHT_MAX;
        }
    }
    this->n_valid_edges = valid_edges;
    this->n_valid_vertices = valid_vertices;

    myfile.close();
    double runtime = (std::clock() - t) / CLOCKS_PER_SEC;
    std::cout << "Map size: " << rows << "x" << cols << " with ";
    cout << endpoints.size() << " endpoints and " << agent_home_locations.size()
         << " home stations." << std::endl;
    std::cout << "Done! (" << runtime << " s)" << std::endl;
    return true;
}

void KivaGrid::preprocessing(bool consider_rotation, std::string log_dir) {
    // std::cout << "*** PreProcessing map ***" << std::endl;
    spdlog::info("*** PreProcessing map ***");
    clock_t t = std::clock();
    this->consider_rotation = consider_rotation;

    if (this->task_type == TaskType::FREE_TO_FREE) {
        // These task-sampling locations are needed even when heuristics are
        // loaded from disk, not only when they are recomputed.
        if (this->free_locations.size() > 5000) {
            mt19937 rng(this->seed);
            this->task_free_locations = sample_n_without_replacement(
                this->free_locations, 1000, rng);
        } else {
            this->task_free_locations = this->free_locations;
        }

        this->initialize_free_locations_weights();
    }

    fs::path table_save_path(log_dir);
    if (consider_rotation)
        table_save_path /= map_name + "_rotation_heuristics_table.txt";
    else
        table_save_path /= map_name + "_heuristics_table.txt";
    std::ifstream myfile(table_save_path.c_str());
    bool succ = false;
    if (myfile.is_open()) {
        succ = load_heuristics_table(myfile);
        myfile.close();
    }

    if (!succ) {
        if (this->task_type == TaskType::ENDPOINT_TO_ENDPOINT ||
            this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
            for (auto endpoint : this->endpoints) {
                this->heuristics[endpoint] = compute_heuristics(endpoint);
            }

            // Under r mode, agent home location is separated from endpoints
            if (this->task_type == TaskType::ENDPOINT_TO_ENDPOINT) {
                for (auto home : this->agent_home_locations) {
                    this->heuristics[home] = compute_heuristics(home);
                }
            }
            // Under w mode, home location is endpoints but need additional
            // heuristics to workstations
            else if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
                for (auto workstation : this->workstations) {
                    this->heuristics[workstation] =
                        compute_heuristics(workstation);
                }
            }
        } else if (this->task_type == TaskType::FREE_TO_FREE) {
            // Compute heuristics for the task free locations.
            for (auto free_loc : this->task_free_locations) {
                this->heuristics[free_loc] = compute_heuristics(free_loc);
            }
        }

        save_heuristics_table(table_save_path.string());
    } else {
        spdlog::info("Loaded heuristics table from {}",
                     table_save_path.string());
    }

    double runtime = (std::clock() - t) / CLOCKS_PER_SEC;
    // std::cout << "Done! (" << runtime << " s)" << std::endl;
    spdlog::info("Done preprocessing! ({} s)", runtime);
}

double KivaGrid::get_avg_task_len() const {
    double total_task_len = 0.0;
    int n_tasks = 0;
    if (this->task_type == TaskType::ENDPOINT_TO_ENDPOINT) {
        for (auto endpoint1 : this->endpoints) {
            for (auto endpoint2 : this->endpoints) {
                if (endpoint1 != endpoint2) {
                    total_task_len += this->get_heuristic(endpoint2, endpoint1);
                    n_tasks += 1;
                }
            }
        }
    } else if (this->task_type == TaskType::WORKSTATION_TO_ENDPOINT) {
        for (auto workstation : this->workstations) {
            for (auto endpoint2 : this->endpoints) {
                total_task_len += this->get_heuristic(endpoint2, workstation);
                n_tasks += 1;
            }
        }
    } else if (this->task_type == TaskType::FREE_TO_FREE) {
        for (int i = 0; i < this->task_free_locations.size(); i++) {
            for (int j = i + 1; j < this->task_free_locations.size(); j++) {
                if (i != j) {
                    total_task_len +=
                        this->get_heuristic(this->task_free_locations[j],
                                            this->task_free_locations[i]);
                    n_tasks += 1;
                }
            }
        }
    }
    return total_task_len / n_tasks;
}

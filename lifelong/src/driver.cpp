#include <boost/filesystem.hpp>
#include <boost/program_options.hpp>

#include "ID.h"
#include "KivaSystem.h"

void check_parameters(const boost::program_options::variables_map& vm) {
    // For any algorithm, the simulation window should be no larger than the
    // planning window
    if (vm["simulation_window"].as<int>() > vm["planning_window"].as<int>()) {
        spdlog::error(
            "The simulation window should be <= the planning window. "
            "Current values are simulation_window={}, planning_window={}.",
            vm["simulation_window"].as<int>(), vm["planning_window"].as<int>());
        exit(1);
    }

    if (vm["solver"].as<string>() == "MDPIBT" ||
        vm["solver"].as<string>() == "EPIBT") {
        // When the scenario if not SMART, the planning/simulation window of
        // RHCR and MD-PIBT/EPIBT must be the same
        if (vm["scenario"].as<string>() != "SMART") {
            if (vm["pibt_window_size"].as<int>() !=
                vm["pibt_sim_window"].as<int>()) {
                spdlog::error(
                    "For solver {}, when scenario is not SMART, the "
                    "pibt_window_size and pibt_sim_window must be the same. "
                    "Current values are pibt_window_size={}, "
                    "pibt_sim_window={}.",
                    vm["solver"].as<string>(), vm["pibt_window_size"].as<int>(),
                    vm["pibt_sim_window"].as<int>());
                exit(1);
            }
        }

        // The PIBT simulation window should be no larger than the PIBT planning
        // window
        if (vm["pibt_sim_window"].as<int>() >
            vm["pibt_window_size"].as<int>()) {
            spdlog::error(
                "The PIBT simulation window should be <= the PIBT planning "
                "window. "
                "Current values are pibt_sim_window={}, pibt_window_size={}.",
                vm["pibt_sim_window"].as<int>(),
                vm["pibt_window_size"].as<int>());
            exit(1);
        }
    }
}

void set_parameters(BasicSystem& system,
                    const boost::program_options::variables_map& vm) {
    system.outfile = vm["output"].as<std::string>();
    system.screen = vm["screen"].as<int>();
    system.log = vm["log"].as<bool>();
    system.num_of_drives = vm["agentNum"].as<int>();
    system.time_limit = vm["cutoffTime"].as<int>();
    system.overall_time_limit = vm["OverallCutoffTime"].as<int>();
    system.simulation_window = vm["simulation_window"].as<int>();
    system.planning_window = vm["planning_window"].as<int>();
    system.travel_time_window = vm["travel_time_window"].as<int>();
    system.consider_rotation = vm["rotation"].as<bool>();
    system.k_robust = vm["robust"].as<int>();
    system.hold_endpoints = vm["hold_endpoints"].as<bool>();
    system.useDummyPaths = vm["dummy_paths"].as<bool>();
    system.save_result = vm["save_result"].as<bool>();
    system.save_solver = vm["save_solver"].as<bool>();
    system.save_config = vm["save_config"].as<bool>();
    system.save_paths = vm["save_paths"].as<bool>();
    system.stop_at_traffic_jam = vm["stop_at_traffic_jam"].as<bool>();
    system.rotation_time = vm["rotation_time"].as<int>();
    if (vm.count("seed"))
        system.seed = vm["seed"].as<int>();
    else
        system.seed = (int)time(0);
    srand(system.seed);
}

MAPFSolver* set_solver(const BasicGraph& G,
                       const boost::program_options::variables_map& vm) {
    string solver_name = vm["single_agent_solver"].as<string>();
    SingleAgentSolver* path_planner;
    MAPFSolver* mapf_solver;
    if (solver_name == "ASTAR") {
        path_planner = new StateTimeAStar();
    } else if (solver_name == "SIPP") {
        path_planner = new SIPP();
    } else {
        cout << "Single-agent solver " << solver_name << "does not exist!"
             << endl;
        exit(-1);
    }

    // Set parameters for the path planner
    path_planner->rotation_time = vm["rotation_time"].as<int>();

    solver_name = vm["solver"].as<string>();
    int num_of_agents = vm["agentNum"].as<int>();
    int screen = vm["screen"].as<int>();
    int seed = vm.count("seed") ? vm["seed"].as<int>() : (int)time(0);
    bool consider_rotation = vm["rotation"].as<bool>();
    int planning_window = vm["planning_window"].as<int>();
    int simulation_window = vm["simulation_window"].as<int>();
    string scenario = vm["scenario"].as<string>();
    if (solver_name == "ECBS") {
        ECBS* ecbs =
            new ECBS(G, *path_planner, num_of_agents, seed, screen,
                     consider_rotation, planning_window, simulation_window);
        ecbs->potential_function = vm["potential_function"].as<string>();
        ecbs->potential_threshold = vm["potential_threshold"].as<double>();
        ecbs->suboptimal_bound = vm["suboptimal_bound"].as<double>();
        mapf_solver = ecbs;
    } else if (solver_name == "PBS") {
        PBS* pbs =
            new PBS(G, *path_planner, num_of_agents, seed, screen,
                    consider_rotation, planning_window, simulation_window);
        pbs->lazyPriority = vm["lazyP"].as<bool>();
        bool prioritize_start = vm["prioritize_start"].as<bool>();
        if (vm["hold_endpoints"].as<bool>() or vm["dummy_paths"].as<bool>())
            prioritize_start = false;
        pbs->prioritize_start = prioritize_start;
        pbs->setRT(vm["CAT"].as<bool>(), vm["prioritize_start"].as<bool>());
        mapf_solver = pbs;
    } else if (solver_name == "WHCA") {
        int n_iter_limit =
            vm.count("n_iter_limit") ? vm["n_iter_limit"].as<int>() : INT_MAX;
        mapf_solver = new WHCAStar(G, *path_planner, num_of_agents, seed,
                                   screen, consider_rotation, planning_window,
                                   simulation_window, n_iter_limit);
    } else if (solver_name == "LRA") {
        mapf_solver =
            new LRAStar(G, *path_planner, num_of_agents, seed, screen,
                        consider_rotation, planning_window, simulation_window);
    } else if (solver_name == "MDPIBT") {
        mapf_solver = new MDPIBT(
            G, *path_planner, num_of_agents, seed, screen, consider_rotation,
            planning_window, simulation_window,
            vm["pibt_window_size"].as<int>(), vm["pibt_sim_window"].as<int>(),
            vm["pibt_max_replan"].as<int>(),
            vm["mdpibt_max_bump_agents"].as<int>(),
            vm["mdpibt_allow_replan_l2h"].as<bool>(),
            vm["mdpibt_allow_multi_hard_fail"].as<bool>(),
            vm["mdpibt_add_soft_edges"].as<bool>(),
            vm["mdpibt_get_path_mode"].as<string>(),
            vm["pibt_order_strategy"].as<string>(),
            vm["mdpibt_SF_parent_selection"].as<string>(),
            vm["mdpibt_HF_parent_selection"].as<string>());
    } else if (solver_name == "EPIBT") {
        mapf_solver = new EPIBT(
            G, *path_planner, num_of_agents, seed, screen, consider_rotation,
            planning_window, simulation_window,
            vm["pibt_window_size"].as<int>(), vm["pibt_sim_window"].as<int>(),
            vm["pibt_max_replan"].as<int>(),
            vm["pibt_order_strategy"].as<string>(),
            vm["epibt_use_mdpibt_revisit_inc"].as<bool>());
    } else if (solver_name == "PIBT") {
        mapf_solver =
            new PIBT(G, *path_planner, num_of_agents, seed, screen,
                     consider_rotation, planning_window, simulation_window,
                     vm["pibt_order_strategy"].as<string>());
    } else {
        cout << "Solver " << solver_name << "does not exist!" << endl;
        exit(-1);
    }

    mapf_solver->scenario = scenario;

    if (vm["id"].as<bool>()) {
        return new ID(G, *path_planner, *mapf_solver);
    } else {
        return mapf_solver;
    }
}

int main(int argc, char** argv) {
    namespace po = boost::program_options;
    // Declare the supported options.
    po::options_description desc("Allowed options");
    // clang-format off
	desc.add_options()
		("help", "produce help message")
		("scenario", po::value<std::string>()->required(), "scenario (SORTING, KIVA, ONLINE, BEE, MANUFACTURE, GREYORANGE)")
		("map,m", po::value<std::string>()->required(), "input map file")
		("task", po::value<std::string>()->default_value(""), "input task file")
        ("agents", po::value<std::string>()->default_value(""), "input agents file. Used by GREYORANGE scenario.")
		("output,o", po::value<std::string>()->default_value("output"), "output folder name")
		("agentNum,k", po::value<int>()->required(), "number of drives")
		("cutoffTime,t", po::value<int>()->default_value(60), "cutoff time (seconds) each time MAPF solver is called")
        ("OverallCutoffTime", po::value<int>()->default_value(INT_MAX / 2), "cutoff time (seconds) of the simulation")
		("seed,d", po::value<int>(), "random seed")
		("screen,s", po::value<int>()->default_value(1), "screen option (0: none; 1: results; 2:all)")
		("solver", po::value<string>()->default_value("EPIBT"), "solver (LRA, PBS, WHCA, ECBS, MDPIBT)")
		("id", po::value<bool>()->default_value(false), "independence detection")
		("single_agent_solver", po::value<string>()->default_value("SIPP"), "single-agent solver (ASTAR, SIPP)")
		("lazyP", po::value<bool>()->default_value(false), "use lazy priority")
		("simulation_time", po::value<int>()->default_value(5000), "run simulation")
		("simulation_window", po::value<int>()->default_value(5), "call the planner every simulation_window timesteps")
		("travel_time_window", po::value<int>()->default_value(0), "consider the traffic jams within the given window")
		("planning_window", po::value<int>()->default_value(INT_MAX / 2),
		        "the planner outputs plans with first planning_window timesteps collision-free")
		("potential_function", po::value<string>()->default_value("NONE"), "potential function (NONE, SOC, IC)")
		("potential_threshold", po::value<double>()->default_value(0), "potential threshold")
		("rotation", po::value<bool>()->default_value(false), "consider rotation")
        ("rotation_time", po::value<int>()->default_value(1), "number of timesteps to rotate. should be >= 1")
		("robust", po::value<int>()->default_value(0), "k-robust (for now, only work for PBS)")
		("CAT", po::value<bool>()->default_value(false), "use conflict-avoidance table")
		// ("PG", po::value<bool>()->default_value(false),
		//        "reuse the priority graph of the goal node of the previous search")
		("hold_endpoints", po::value<bool>()->default_value(false),
		        "Hold endpoints from Ma et al, AAMAS 2017")
		("dummy_paths", po::value<bool>()->default_value(false),
				"Find dummy paths from Liu et al, AAMAS 2019")
		("prioritize_start", po::value<bool>()->default_value(true), "Prioritize waiting at start locations")
		("suboptimal_bound", po::value<double>()->default_value(1), "Suboptimal bound for ECBS")
		("log", po::value<bool>()->default_value(false), "save the search trees (and the priority trees)")
        ("force_new_logdir", po::value<bool>()->default_value(false), "Force the program to create new hash tables even if it already exists.")
        ("save_config", po::value<bool>()->default_value(true), "Whether to save the config used for the run to disk.")
        ("save_paths", po::value<bool>()->default_value(true), "Whether to save the paths to disk.")
        ("save_result", po::value<bool>()->default_value(true), "Save result on disk.")
        ("save_solver", po::value<bool>()->default_value(true), "Save solver result on disk.")
        ("save_heuristics_table", po::value<bool>()->default_value(true), "Save heuristics table on disk.")
        ("stop_at_traffic_jam", po::value<bool>()->default_value(true), "Whether to stop at traffic jam. Usually we want to stop for better performance.")
        ("left_w_weight", po::value<double>()->default_value(1.0), "weight of the workstations on the left border.")
        ("right_w_weight", po::value<double>()->default_value(1.0), "weight of the workstations on the right border.")
        ("n_station_types", po::value<int>()->default_value(3), "number of types of manufacture stations for manufacture scenario.")
        ("station_wait_times", po::value<std::vector<int>>()->multitoken()->default_value(vector<int>{1, 5, 10}), "wait time of each type of manufacture station.")
        ("pibt_window_size", po::value<int>()->default_value(5), "Planning window size for MD-PIBT and EPIBT.")
        ("pibt_sim_window", po::value<int>()->default_value(1), "Simulation window size for MD-PIBT and EPIBT.")
        ("pibt_max_replan", po::value<int>()->default_value(10), "Maximum number of replan for MD-PIBT solver and max revisited of EPIBT.")
        ("pibt_order_strategy", po::value<string>()->default_value("distance_to_goal"), "Strategy to order agents in PIBT-based algorithms. (agent_id, elapsed_time, distance_to_goal)")
        ("epibt_use_mdpibt_revisit_inc", po::value<bool>()->default_value(false), "Whether to use MD-PIBT's logic of incrementing max attempt in EPIBT.")
        ("mdpibt_max_bump_agents", po::value<int>()->default_value(INT_MAX), "Maximum number of agents that each agent can bump into for MD-PIBT solver. Only used for MD-PIBT solver.")
        ("mdpibt_get_path_mode", po::value<string>()->default_value("avoid_visited"), "Mode for getting next path for MD-PIBT solver. (avoid_visited, avoid_high_p_and_curr)")
        ("mdpibt_allow_replan_l2h", po::value<bool>()->default_value(true), "Allow low priority agents to ask high priority agents to replan in MD-PIBT solver. Only used for MD-PIBT solver.")
        ("mdpibt_allow_multi_hard_fail", po::value<bool>()->default_value(false), "Allow multiple hard failures in MD-PIBT solver. Only used for MD-PIBT solver.")
        ("mdpibt_add_soft_edges", po::value<bool>()->default_value(false), "Whether to add soft edges in the dependency graph in MD-PIBT solver. Only used for MD-PIBT solver.")
        ("mdpibt_SF_parent_selection", po::value<string>()->default_value("latest"), "Parent selection strategy at the time of soft failure for MD-PIBT solver. (random, earliest, latest). Only used for MD-PIBT solver.")
        ("mdpibt_HF_parent_selection", po::value<string>()->default_value("earliest"), "Parent selection strategy at the time of hard failure for MD-PIBT solver. (random, earliest, latest). Only used for MD-PIBT solver.")
		;
    // clang-format on
    po::variables_map vm;
    try {
        po::store(po::parse_command_line(argc, argv, desc), vm);
    } catch (const po::error& e) {
        std::cerr << "Error parsing command line: " << e.what() << std::endl;
        std::cerr << desc << std::endl;
        return 1;
    }

    if (vm.count("help")) {
        std::cout << desc << std::endl;
        return 1;
    }

    check_parameters(vm);

    // Set up logger
    auto console_logger = spdlog::default_logger()->clone("Planner");
    spdlog::set_default_logger(console_logger);

    po::notify(vm);

    // check params
    if (vm["hold_endpoints"].as<bool>() or vm["dummy_paths"].as<bool>()) {
        if (vm["hold_endpoints"].as<bool>() and vm["dummy_paths"].as<bool>()) {
            std::cerr << "Hold endpoints and dummy paths cannot be used "
                         "simultaneously"
                      << endl;
            exit(-1);
        }
        if (vm["simulation_window"].as<int>() != 1) {
            std::cerr << "Hold endpoints and dummy paths can only work when "
                         "the simulation window is 1"
                      << endl;
            exit(-1);
        }
        if (vm["planning_window"].as<int>() < INT_MAX / 2) {
            std::cerr << "Hold endpoints and dummy paths cannot work with "
                         "planning windows"
                      << endl;
            exit(-1);
        }
    }

    // make dictionary
    bool force_new_logdir = vm["force_new_logdir"].as<bool>();
    boost::filesystem::path dir(vm["output"].as<std::string>() + "/");

    int seed = vm.count("seed") ? vm["seed"].as<int>() : (int)time(0);

    // Remove previous dir if necessary.
    if (boost::filesystem::exists(dir) && force_new_logdir) {
        boost::filesystem::remove_all(dir);
    }

    // Make a new log dir only if we need to log something
    if (vm["log"].as<bool>() || vm["save_heuristics_table"].as<bool>() ||
        vm["save_result"].as<bool>() || vm["save_solver"].as<bool>()) {
        boost::filesystem::create_directories(dir);
        if (vm["log"].as<bool>()) {
            boost::filesystem::path dir1(dir / "goal_nodes");
            boost::filesystem::path dir2(dir / "search_trees");
            boost::filesystem::create_directories(dir1);
            boost::filesystem::create_directories(dir2);
        }
    }

    if (vm["scenario"].as<string>() == "KIVA") {
        KivaGrid G;
        G.seed = seed;
        G.screen = vm["screen"].as<int>();
        G.hold_endpoints = vm["hold_endpoints"].as<bool>();
        G.useDummyPaths = vm["dummy_paths"].as<bool>();
        G._save_heuristics_table = vm["save_heuristics_table"].as<bool>();
        G.rotation_time = vm["rotation_time"].as<int>();
        std::ifstream i(vm["map"].as<std::string>());
        json map_json;
        i >> map_json;
        if (!G.load_map_from_jsonstr(map_json.dump(4),
                                     vm["left_w_weight"].as<double>(),
                                     vm["right_w_weight"].as<double>())) {
            return -1;
        }
        MAPFSolver* solver = set_solver(G, vm);
        KivaSystem system(G, *solver);
        set_parameters(system, vm);
        G.preprocessing(system.consider_rotation, "maps/heuristics");
        system.start_time = clock();
        system.simulate(vm["simulation_time"].as<int>());
        return 0;
    } else {
        cout << "Scenario " << vm["scenario"].as<string>() << "does not exist!"
             << endl;
        return -1;
    }
}

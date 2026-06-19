#pragma once
#include <algorithm>
#include <boost/algorithm/string.hpp>
#include <boost/heap/fibonacci_heap.hpp>
#include <boost/tokenizer.hpp>
#include <boost/unordered_map.hpp>
#include <boost/unordered_set.hpp>
#include <cfloat>
#include <chrono>
#include <ctime>
#include <fstream>
#include <iostream>
#include <list>
#include <map>
#include <queue>
#include <random>
#include <stdexcept>
#include <thread>
#include <tuple>
#include <utility>
#include <vector>

#include "fmt/format.h"
#include "nlohmann/json.hpp"
#include "spdlog/spdlog.h"

using boost::unordered_map;
using boost::unordered_set;
using boost::heap::compare;
using boost::heap::fibonacci_heap;

using std::cout;
using std::deque;
using std::discrete_distribution;
using std::endl;
using std::list;
using std::make_pair;
using std::make_tuple;
using std::map;
using std::max;
using std::min;
using std::mt19937;
using std::ostream;
using std::pair;
using std::queue;
using std::runtime_error;
using std::set;
using std::shared_ptr;
using std::string;
using std::to_string;
using std::tuple;
using std::vector;

using json = nlohmann::json;

// #include <boost/graph/adjacency_list.hpp>
// typedef boost::adjacency_list_traits<int, int, boost::undirectedS >
// confilctGraph_t; typedef confilctGraph_t::vertex_descriptor vertex_t; typedef
// confilctGraph_t::edge_descriptor edge_t;

enum heuristics_type { NONE, CG, DG, WDG, STRATEGY_COUNT };

// Type of tasks
// WORKSTATION_TO_ENDPOINT: tasks between workstations and endpoints
// ENDPOINT_TO_ENDPOINT: tasks between endpoints
// FREE_TO_FREE: tasks between free locations
enum TaskType { WORKSTATION_TO_ENDPOINT, ENDPOINT_TO_ENDPOINT, FREE_TO_FREE };
const unordered_map<TaskType, string> task_type_names = {
    {WORKSTATION_TO_ENDPOINT, "WORKSTATION_TO_ENDPOINT"},
    {ENDPOINT_TO_ENDPOINT, "ENDPOINT_TO_ENDPOINT"},
    {FREE_TO_FREE, "FREE_TO_FREE"}};

// Mode for getting next path for MD-PIBT
// 1. AVOID_VISITED: proposed path shall avoid collisions with safe paths of
// visited agents
// 2. AVOID_HIGH_P_AND_CURR: proposed path shall avoid collisions with safe
// paths of higher priority, and currently planned paths of agents planned in
// the current MD-PIBT call.
enum GetPathMode { AVOID_VISITED, AVOID_HIGH_P_AND_CURR };
const unordered_map<GetPathMode, string> get_path_mode_names = {
    {GetPathMode::AVOID_VISITED, "avoid_visited"},
    {GetPathMode::AVOID_HIGH_P_AND_CURR, "avoid_high_p_and_curr"}};
const unordered_map<string, GetPathMode> get_path_mode_map = {
    {"avoid_visited", GetPathMode::AVOID_VISITED},
    {"avoid_high_p_and_curr", GetPathMode::AVOID_HIGH_P_AND_CURR}};

// Methods to sort agents in PIBT-based algorithms
enum PIBTAgentOrder { ELAPSED_TIME, DISTANCE_TO_GOAL, AGEND_ID };
const unordered_map<PIBTAgentOrder, string> pibt_agent_sort_names = {
    {AGEND_ID, "agent_id"},
    {ELAPSED_TIME, "elapsed_time"},
    {DISTANCE_TO_GOAL, "distance_to_goal"}};
const unordered_map<string, PIBTAgentOrder> pibt_agent_sort_map = {
    {"agent_id", AGEND_ID},
    {"elapsed_time", ELAPSED_TIME},
    {"distance_to_goal", DISTANCE_TO_GOAL}};

// MD-PIBT parent selection strategy
enum WinPIBTParentSelection { RANDOM, EARLIEST, LATEST };
const unordered_map<WinPIBTParentSelection, string>
    win_pibt_parent_selection_names = {{RANDOM, "random"},
                                       {EARLIEST, "earliest"},
                                       {LATEST, "latest"}};
const unordered_map<string, WinPIBTParentSelection> parent_selection_map = {
    {"random", RANDOM},
    {"earliest", EARLIEST},
    {"latest", LATEST}};

typedef tuple<int, int, int, int, bool> Constraint;
typedef tuple<int, int, int, int, int> Conflict;
// typedef vector<unordered_set<std::tuple<int, int, int> > > ConstraintTable;
// [t_min, t_max), have conflicts or not
typedef tuple<int, int, bool> Interval;
#define INTERVAL_MAX 10000

ostream& operator<<(ostream& os, const Constraint& constraint);

ostream& operator<<(ostream& os, const Conflict& conflict);

ostream& operator<<(ostream& os, const Interval& interval);

// According to https://stackoverflow.com/a/40854664, we need to add a
// operator<<() for vector<int> so that boost can automatically cast the
// default vector parameter value. We need this specifically for the
// `station_wait_times` command line argument.
namespace std {
ostream& operator<<(ostream& os, const vector<int>& vec);
}

vector<list<int>> read_int_vec(string fname, int team_size);
vector<list<tuple<int, int, int, int>>> read_tuple_vec(string fname,
                                                       int team_size);

template <typename T>
vector<T> sample_n_without_replacement(const vector<T>& v, size_t n,
                                       mt19937& rng) {
    if (n > v.size()) {
        throw std::invalid_argument("n cannot be larger than v.size()");
    }

    vector<T> tmp = v;  // copy
    std::shuffle(tmp.begin(), tmp.end(), rng);
    return vector<T>(tmp.begin(), tmp.begin() + n);
}

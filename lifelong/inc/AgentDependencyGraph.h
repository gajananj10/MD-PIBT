#pragma once
#include "SIPP.h"
#include "common.h"

enum EdgeType { HARD, SOFT };

const unordered_map<EdgeType, string> EdgeTypeStr = {
    {HARD, "HARD"},
    {SOFT, "SOFT"},
};

struct Edge {
    int from;       // parent agent id
    int to;         // child agent id
    EdgeType type;  // edge type

    Edge(int from, int to, EdgeType type) : from(from), to(to), type(type) {
    }
};

// Each agent is a node in the dependency graph
struct Agent {
    int id = -1;        // agent id
    int path_idx = 0;   // which path in `all_paths` the agent is being tried
    int n_attempt = 0;  // number of replan attempts for this agent
    vector<Path> all_paths;            // all possible paths for the agent
    deque<shared_ptr<Edge>> parents;   // incoming edges
    deque<shared_ptr<Edge>> children;  // outgoing edges

    Agent() {
    }
    Agent(int id, vector<Path>&& all_paths)
        : id(id),
          all_paths(std::move(all_paths)),
          n_attempt(0),
          path_idx(0),
          parents(deque<shared_ptr<Edge>>()),
          children(deque<shared_ptr<Edge>>()) {
    }
};

class AgentDependencyGraph {
public:
    AgentDependencyGraph(const BasicGraph& G, int seed, int max_replan,
                         int max_bump_agents, int screen,
                         string get_path_mode_str);

    void add_agent(int agent_id, vector<Path>&& all_paths);

    // Add a directed edge from agent `from` to agent `to`
    void add_edge(int from, int to, EdgeType type);

    // Remove the directed edge from agent `from` to agent `to`
    void remove_edge(int from, int to);

    // Function to remove all edges in the graph
    void remove_all_edges();

    // Check if an agent exists in the graph
    bool agent_exists(int agent_id) const;

    // Find a path that avoids conflicts with higher-priority agents. It is okay
    // to bump into lower priority agents. Return a list of agents that the path
    // conflicts with.
    tuple<Path, set<int>> get_agent_path(int agent_id, int priority,
                                         const ReservationTable& rt,
                                         const vector<int>& agents_priority,
                                         const Path& safe_path,
                                         const set<int>& replanned_agents,
                                         const set<int>& ever_replanned_agents);

    // Get the attempt count of an agent
    int get_agent_n_attempt(int agent_id) const;

    // Increment n attempt of an agent
    void increment_agent_n_attempt(int agent_id);

    // Get path index of an agent
    int get_agent_path_index(int agent_id) const;

    // Get all paths of an agent
    const vector<Path>& get_agent_all_paths(int agent_id) const;

    int get_latest_parent(int agent_id);

    int get_earliest_parent(int agent_id);

    int get_random_parent(int agent_id);

    int get_parent(WinPIBTParentSelection strategy, int agent_id);

    int n_hard_parents(int agent_id) const;

    bool has_parent(int agent_id) const;

    vector<int> get_all_parents(int agent_id) const;

    // Clear and rebuild the graph from the current start state
    bool reset(const vector<Path>& solution,
               const vector<vector<Task>>& goal_locations,
               int pibt_window_size, clock_t start_time,
               double time_limit_sec);

    // Function to reset all path indices
    void reset_path_indices();

    // Remove dependency. Return agents that are invoked by this function in
    // `affected_agents`. This should be all hard descendants of `curr_agent`.
    void remove_dependency(int curr_agent, vector<int>& affected_agents);

    // Convert incoming soft edges of `agents` to hard edges.
    void convert_dependency(vector<int> agents);

private:
    const BasicGraph& G;

    // unordered_map<int, Agent> agents;  // agent_id -> Agent
    vector<Agent> agents;  // agent_id -> Agent

    mt19937 gen;

    // Maximum number of replans allowed per agent
    int max_replan = 0;

    // Maximun number of agents that each agent can bump into
    int max_bump_agents = INT_MAX;

    int screen;

    GetPathMode get_path_mode = GetPathMode::AVOID_VISITED;

    bool is_time_limit_exceeded(clock_t start_time,
                                double time_limit_sec) const;

    // Generate all possible paths of size `pibt_window_size` from start state
    bool gen_all_possible_paths(const State& start,
                                const vector<Task>& goal_locations,
                                int pibt_window_size, vector<Path>& out_paths,
                                clock_t start_time, double time_limit_sec);

    // Compute the cost of a path given goal locations
    double compute_path_cost(const Path& path,
                             const vector<Task>& goal_locations);

    // Count the number of wait actions in the path
    int count_path_n_waits(const Path& path);

    // Count the number of rotation actions in the path
    int count_path_n_rotations(const Path& path);

    // Assert that an agent exists in the graph.
    void assert_agent_exists(int agent_id, string from_func) const;

    // Return true if the colliding agents include any higher-priority agents
    bool collides_with_higher_priority_agents(
        int priority, const set<int>& colliding_agents,
        const vector<int>& agents_priority);

    // Return true if the colliding agents include any replanned agents
    bool collides_with_replanned_agents(const set<int>& colliding_agents,
                                        const set<int>& replanned_agents,
                                        int agent_id);

    // Return true if the colliding agents include any agents that are visited.
    bool collides_with_visited_agents(const set<int>& colliding_agents,
                                      const set<int>& ever_replanned_agents,
                                      int agent_id);
};

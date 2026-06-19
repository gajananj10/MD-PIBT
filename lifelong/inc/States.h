#pragma once
#include "common.h"

struct State {
    int location;
    int timestep;
    int orientation;
    bool is_tasking_wait;  // is waiting in order to finish task
    bool is_rotating;      // is waiting in order to finish rotation

    State wait() const {
        return State(location, timestep + 1, orientation);
    }

    void operator=(const State& other) {
        timestep = other.timestep;
        location = other.location;
        orientation = other.orientation;
        is_tasking_wait = other.is_tasking_wait;
        is_rotating = other.is_rotating;
    }

    bool operator==(const State& other) const {
        return timestep == other.timestep && location == other.location &&
               orientation == other.orientation &&
               is_tasking_wait == other.is_tasking_wait &&
               is_rotating == other.is_rotating;
    }

    bool operator!=(const State& other) const {
        return timestep != other.timestep || location != other.location ||
               orientation != other.orientation ||
               is_tasking_wait != other.is_tasking_wait ||
               is_rotating != other.is_rotating;
    }

    State()
        : location(-1),
          timestep(-1),
          orientation(-1),
          is_tasking_wait(false),
          is_rotating(false) {
    }

    State(int location, int timestep = -1, int orientation = -1,
          bool is_tasking_wait = false, bool is_rotating = false)
        : location(location),
          timestep(timestep),
          orientation(orientation),
          is_tasking_wait(is_tasking_wait),
          is_rotating(is_rotating) {
    }
    State(const State& other) {
        location = other.location;
        timestep = other.timestep;
        orientation = other.orientation;
        is_tasking_wait = other.is_tasking_wait;
        is_rotating = other.is_rotating;
    }
};

// A path is a sequence of states
typedef std::vector<State> Path;

// A struct used for sorting paths
struct PathWithMeta {
    Path path;
    double dist_to_goals;
    int n_rotations;
    int n_waits;

    PathWithMeta(const Path& path, double dist_to_goals, int n_rotations,
                 int n_waits)
        : path(path),
          dist_to_goals(dist_to_goals),
          n_rotations(n_rotations),
          n_waits(n_waits) {
    }

    PathWithMeta(Path&& path, double dist_to_goals, int n_rotations,
                 int n_waits)
        : path(std::move(path)),
          dist_to_goals(dist_to_goals),
          n_rotations(n_rotations),
          n_waits(n_waits) {
    }
};

// Output operator overloads
std::ostream& operator<<(std::ostream& out, const State& s);
std::ostream& operator<<(std::ostream& out, const Path& path);

// Hash function for State to be used in boost unordered containers
// We need two hash functions.
// 1. A hasher for location, timestep, and orientation to detect duplicate paths
// 2. A hasher for location, and timestep to detect duplicate space-time
//    footprint of a path

// hash by location, timestep, and orientation
struct StateHasherLocTimeOri {
    std::size_t operator()(State const& n) const {
        std::size_t seed = 0;
        boost::hash_combine(seed, n.location);
        boost::hash_combine(seed, n.timestep);
        boost::hash_combine(seed, n.orientation);
        return seed;
    }
};

struct StateEqualLocTimeOri {
    bool operator()(State const& a, State const& b) const {
        return a.location == b.location && a.timestep == b.timestep &&
               a.orientation == b.orientation;
    }
};

// hash only by location and timestep (different semantics)
struct StateHasherLocTime {
    std::size_t operator()(State const& n) const {
        std::size_t seed = 0;
        boost::hash_combine(seed, n.location);
        boost::hash_combine(seed, n.timestep);
        return seed;
    }
};

struct StateEqualLocTime {
    bool operator()(State const& a, State const& b) const {
        return a.location == b.location && a.timestep == b.timestep;
    }
};

// Generic path hasher templated on state hasher
template <class StateHasher>
struct PathHasher {
    std::size_t operator()(Path const& p) const {
        StateHasher h;
        std::size_t seed = 0;
        for (auto const& s : p) {
            boost::hash_combine(seed, h(s));
        }
        return seed;
    }
};

// Generic path equality templated on state equal
template <class StateEqual>
struct PathEq {
    bool operator()(Path const& a, Path const& b) const {
        if (a.size() != b.size())
            return false;
        StateEqual eq;
        for (std::size_t i = 0; i < a.size(); ++i) {
            if (!eq(a[i], b[i]))
                return false;
        }
        return true;
    }
};

// Path hasher and equal using location, timestep, and orientation
using PathHasherLocTimeOri = PathHasher<StateHasherLocTimeOri>;
using PathEqLocTimeOri = PathEq<StateEqualLocTimeOri>;

// Path hasher and equal using location and timestep
using PathHasherLocTime = PathHasher<StateHasherLocTime>;
using PathEqLocTime = PathEq<StateEqualLocTime>;

void from_json(const json &j, State &s);

void to_json(json& j, const State& s);

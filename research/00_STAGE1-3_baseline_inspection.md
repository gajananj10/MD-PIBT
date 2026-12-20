# Stages 1–3: Baseline protection, code inspection, baseline execution

Date: 2026-12-20. Environment: Anthropic cloud container (Linux, Python 3.13.18, GCC system default).

## 1. Repository identity and baseline protection

| Item | Value |
|---|---|
| Repository | `gajananj10/MD-PIBT` (GitHub API: `fork: true`, `parent: lunjohnzhang/MD-PIBT`) |
| Baseline commit | `650da4d33de1b0e226eab293b208f0795897302f` ("correct git author email") |
| Baseline branch | `master` (= `origin/master` = same commit), **never modified** |
| Research branch | `selective-replanning-research` (created from `650da4d`) |
| Push branch | `claude/determined-fermi-s7kusc` (the session's designated push branch; receives the same commits) |

Rule followed: no file outside `research/` is created, edited or deleted. Verify at any time with
`git diff 650da4d --stat -- . ':!research'` (must be empty).

## 2. Code inspected

One-shot (Python, experimental target): `oneshot/MD-PIBT/MDPIBT.py` (924 lines), plus
`oneshot/batch_runner.py`, `EPIBT/epibt.py`, `PIBT/PIBT.py`, `MDPIBT_bigagents/multi_size_MDPIBT.py`.
Lifelong (C++, reference): `lifelong/src/MDPIBT.cpp`, `lifelong/src/AgentDependencyGraph.cpp`, headers.

### 2.1 Data structures (MDPIBT.py)

* `safe_paths[i]`: always-valid fallback path (length `w`) for every agent, carried between windows,
  initially "wait in place". `safe_reservations`: `(t, r, c) -> agent` for all safe paths.
* `reservations` / `agent_paths`: paths of agents planned in the *current component*
  (re-initialised for every root in the `for idx in range(len(agent_order))` loop).
* `AgentNode`: `parents`, `children` (hard edges), `soft_parents`, `soft_children`,
  `all_paths` (enumerated candidate list), `path_attempts` (index of next candidate to try).
* `AgentQueue`: deque of nodes still to plan + dependency cleanup methods.
* `agent_counters[i]`: number of times agent `i` was at the queue front (not reset between components).

### 2.2 Algorithm as implemented

For each agent in priority order, if it has never been visited (`agent_counters == 0`) it becomes a
component root. While the queue is non-empty, the front agent `a`:

1. enumerates `all_paths` if empty (`enumerate_all_paths_window`: BFS over all 5^w move sequences,
   cap 625, sorted by (h(end), deviation-from-goal, `random.random()`));
2. `find_best_path`: scans candidates from `path_attempts`; a candidate is accepted iff
   (i) no vertex/swap collision with `reservations` (planned paths) or `temp_reservations`
   (EPIBT mode: safe paths of unplanned higher-priority or max-replanned agents; PIBT mode: safe paths
   of visited or max-replanned agents), and (ii) it collides with the safe paths of at most
   `max_bump_agents` *unplanned* agents;
3. on success, every agent whose **safe path** collides with `a`'s new path becomes
   * a **hard child** of `a` if it is unplanned (queued at the back), or
   * a **soft child**: `other.add_soft_parent(a)` if it is already planned in this component;
4. on failure with attempts left: pop a parent `p` (strategy digit 1), `clear_subtree(p)`, requeue `p`
   at the front (it keeps its `path_attempts`, so it tries its *next* candidate);
5. on failure with attempts exhausted: clear the subtree of the chosen parent and of **all** remaining
   parents, give `a` its safe path (counted as a forced wait).

After the queue empties, planned paths become the new safe paths.

### 2.3 `clear_subtree` — the invalidation this project targets

`clear_subtree_recursive(p)` removes **every hard descendant** of `p` regardless of whether the
descendant's path is affected by `p`'s eventual new path:

* removes the descendant's path from `reservations` and `agent_paths`;
* resets `path_attempts = 0` **and `all_paths = []`** for every child → each cleared child
  re-runs the full candidate enumeration and sort when it is next planned;
* removes outgoing soft links of cleared nodes.

`add_soft_dependencies` then converts every cleared agent's soft parents into hard parents, and cleared
agents are re-queued at the front if they still have a hard parent, otherwise dropped from the queue
(they keep their safe path for the window unless bumped again).

Crucially, invalidation happens **before** the parent has chosen its new path, so the current code
cannot know which descendants are actually affected. The lifelong C++ (`MDPIBT::clear`,
`AgentDependencyGraph::remove_dependency/convert_dependency`) implements the same whole-subtree
semantics (differences: cleared agents with hard parents are `push_back`ed instead of front-inserted;
safe paths of cleared agents are re-inserted into `rt`).

### 2.4 Observations relevant to the research design (from reading the code)

1. **Why a child exists.** Edge `p → c` exists because `p`'s path collides with `c`'s *safe path*.
   `c`'s planned path was validated against all planned paths at that moment (including `p`'s old path).
   Preserving `c` after `p` changes path therefore requires re-checking `c` against `p`'s **new** path,
   and against every other path in `reservations` that was added or changed after `c` was planned.
2. **Search-semantics trap.** If descendants' paths were simply kept in `reservations` while `p` replans,
   `find_best_path` would treat them as hard obstacles for `p` — this silently changes MD-PIBT
   (the parent could no longer push them). A faithful design must *tentatively* remove them, let `p`
   choose exactly as the original would, then try to *restore* the unaffected ones.
3. **Restoration interacts with the bump bound.** While `p` replans, a removed child counts as
   "unplanned" in the `max_bump_agents` test — same as the original. Restoration happens afterwards.
4. **Cost location.** Re-enumeration of `all_paths` (up to 625 BFS paths + sort per cleared agent) and
   re-scanning candidates are the main avoidable costs; this is what must be measured, not invalidation counts.
5. **RNG confound.** Candidate tie-breaks call `random.random()`. Any change in the number of enumeration
   calls shifts the global RNG stream, so trajectories of A and B diverge even when the algorithmic
   decision is identical. Comparisons must therefore be statistical over many instances/seeds, and the
   implementation should offer an RNG-isolated tie-break (e.g. per-(agent, window) seeded generator)
   for controlled A/B tests — applied identically to both A and B via a wrapper, never by editing the baseline.
6. **Pre-existing quirks (not changed):** mutable default argument `affected_agents=[]` in
   `clear_subtree_recursive` (harmless: always passed explicitly); `pdb.set_trace()` on an
   "unreachable" state; agents dropped from the queue after being visited (`agent_counters > 0`) are never
   re-started as roots in that window and keep their safe path; `verify_no_conflicts` does not check
   obstacles, move legality or starts (hence our independent validator).

## 3. Baseline execution

### 3.1 Dependencies

* One-shot Python: `numpy`, `tqdm` (solver); `pandas` (batch runner); `matplotlib`, `seaborn`, `pillow`
  (plotting/visualisation). Not pre-installed (`tqdm` missing). Installed into a venv:
  `python3 -m venv /home/user/venv-mdpibt && pip install numpy tqdm pandas matplotlib seaborn pillow`
  → numpy 2.5.5, tqdm 4.70.2, pandas 3.1.2, matplotlib 3.11.2, seaborn 0.13.2, pillow 13.0.0.
* Lifelong C++: `apt-get install libboost-program-options-dev libboost-system-dev libboost-filesystem-dev libspdlog-dev libfmt-dev`.
  Builds only with `-DCMAKE_CXX_FLAGS="-include set"` (upstream headers use `std::set` without
  `#include <set>`; newer GCC no longer includes it transitively). Built out-of-tree in
  `/home/user/build-lifelong`; source untouched. Smoke run (README MD-PIBT command, 200 agents,
  `simulation_time 100`) exit 0, throughput 5.34 — `research/logs/lifelong_smoke.log`.

### 3.2 Inputs available

* Small maps: 33 MovingAI maps in `oneshot/maps/small/maps/`, 25 random scenarios each
  (`*-random-{1..25}.scen`, 825 files).
* Large-agent maps: 4 maps, 10 scenarios each (`oneshot/maps/large/scens/`, 40 files).
* Lifelong: 8 JSON maps in `lifelong/maps/`.
* Missing: none required for one-shot experiments. Generated artefacts (heuristics caches, logs, paths)
  are git-ignored and regenerated on demand.

### 3.3 Baseline runs (unmodified `MDPIBT.py`)

Script: `research/scripts/run_baseline.sh`. Configuration (README "Small MDPIBT" example):
`--maxSteps 2x --window_size 3 --max_replans 100 --commit_steps 1 --max_bump_agents 1
--find_path_strat EPIBT --allow_replan_l2h true --parent_selection_strat 10 --seed 0 --timeLimit 600`.

Raw results: `research/results/baseline/baseline_original.csv`; per-run logs in `.../logs/`;
solution arrays in `.../paths/`; independent validation in `.../baseline_validation.jsonl`.

| Map | Scen | N | Success | Flowtime | Makespan | At goal | Runtime (s) |
|---|---|---|---|---|---|---|---|
| random-32-32-20 | 1 | 50 | T | 1565 | 52 | 50/50 | 0.36 |
| random-32-32-20 | 2 | 50 | T | 1454 | 60 | 50/50 | 0.47 |
| random-32-32-20 | 3 | 50 | T | 1459 | 49 | 50/50 | 0.33 |
| random-32-32-20 | 1 | 100 | T | 3410 | 57 | 100/100 | 0.83 |
| random-32-32-20 | 2 | 100 | T | 3502 | 63 | 100/100 | 1.04 |
| random-32-32-20 | 3 | 100 | T | 3236 | 57 | 100/100 | 0.87 |
| random-32-32-20 | 1 | 150 | T | 6214 | 68 | 150/150 | 1.70 |
| random-32-32-20 | 2 | 150 | T | 5964 | 82 | 150/150 | 2.01 |
| random-32-32-20 | 3 | 150 | T | 5846 | 72 | 150/150 | 1.78 |
| random-32-32-20 | 1 | 200 | T | 9579 | 83 | 200/200 | 3.23 |
| random-32-32-20 | 2 | 200 | T | 8750 | 69 | 200/200 | 2.48 |
| random-32-32-20 | 3 | 200 | **F** | 9745 | 112 | 197/200 | 4.07 |
| warehouse-10-20-10-2-1 | 1 | 100 | T | 11443 | 214 | 100/100 | 2.81 |
| warehouse-10-20-10-2-1 | 2 | 100 | **F** | 12152 | 388 | 99/100 | 5.31 |
| warehouse-10-20-10-2-1 | 1 | 200 | **F** | 26596 | 396 | 190/200 | 13.41 |
| warehouse-10-20-10-2-1 | 2 | 200 | **F** | 24834 | 388 | 197/200 | 14.02 |

"F" = step cap `2x` (2 × longest single-agent distance) reached; not a time-limit or crash.
Runtimes are wall-clock on a shared cloud container and are indicative only.

**Independent validation:** 17/17 solution files valid (`tools/validate_solution.py`: starts, map
bounds/obstacles, unit moves, vertex and swap conflicts) — 0 conflicts, 0 illegal moves. The validator
itself was checked on hand-made positive/negative cases (correct, vertex conflict, swap, jump).

**Repeatability:** re-running `random-32-32-20 s1 n150 seed0` gave the identical CSV row
(flowtime 6214, makespan 68). This is evidence of determinism for a fixed seed on this machine, not a
proof (path arrays were overwritten, so only metrics were compared; a byte-level check is planned).

## 4. Limitations so far

* Only seed 0 and two maps run; no runs with `find_path_strat PIBT`, `max_bump_agents > 1`, or the
  large-agent variant yet.
* The baseline solver has no counters for replans/invalidations/candidate evaluations; those will be
  obtained from an instrumented *copy* (wrapper/subclass in `research/`), verified to reproduce the
  baseline's outputs exactly before any algorithmic change.

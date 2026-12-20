# Stage 8a: Literature review

Scope: replanning and plan reuse in PIBT-style and dependency-based MAPF, compared with our selective-restoration variant of MD-PIBT (Stages 4–7, commit db527f9). Reference numbers point to `07_references.md`.

Evidence labels used throughout:
* **[P]** Published claim: what a paper states, taken from its abstract, proceedings page or an extract of its text.
* **[R]** Repository fact: checked in the code in this repository (upstream at commit 650da4d, or our `research/` code).
* **[I]** My interpretation: an analogy or assessment, not a claim made by the cited authors.

Constraint on this review: arXiv full texts were unreachable from this environment, so some descriptions of algorithm internals rely on search extracts. These are marked "(extract)". Before any publication they must be confirmed against the full papers.

---

## 1. The PIBT family

### 1.1 PIBT [1, 2]
* **[P]** PIBT plans one timestep at a time for iterative MAPF.
  * When a low-priority agent blocks a higher-priority one, it inherits that priority.
  * A backtracking protocol keeps agents from getting stuck.
  * All agents reach their goals in finite time on biconnected graphs (journal version [2]).
* **[I]** Within one timestep, PIBT's "backtracking" is a recursive *depth-first* process. A child that fails returns failure to its parent, which tries its next candidate.
  * PIBT does not invalidate plans: each agent has a single vertex per step, and failure unwinds a linked list of dependencies.
  * Hence there is no subtree of previously planned dependants to preserve, and the preservation question first appears with multi-dependency (tree-shaped) graphs.
* **[P]** (via [5]) PIBT restricts its search to paths that collide with at most one other agent.

### 1.2 Causal-PIBT [3]
* **[P]** Causal-PIBT is a time-independent planner extending PIBT with guaranteed reachability. It can be enhanced with an offline MAPF plan.
* **[I]** It concerns execution-time robustness, not plan reuse during a planning episode. It is relevant only as an example of reachability arguments in the PIBT family.

### 1.3 EPIBT [4]
* **[P]** EPIBT has three features:
  * **Multi-action operations.** Rotations, moves and waits are combined into one operation.
  * **Revisiting.** Agents may be *revisited* within a step, i.e. "an agent may change its chosen action even if a valid collision-free action has already been found".
  * **Inheritance of operations.** This enables "the reuse of actions selected by agents in the previous step".
* **[P] (extract, via [5] and a 2026 paper)** EPIBT keeps PIBT's recursive inheritance and backtracking, with each path pushing at most one lower-priority agent.
* **[I]** EPIBT reuses plans **across timesteps**: the previous step's operation is the default next operation.
  * It does not preserve dependants' plans **within** a step after their parent is backtracked.
  * Its revisiting is the opposite of preservation: already-planned agents may be *changed*.
  * A secondary summary states that inherited plans are shifted by one action and a wait is appended. This detail is not confirmed from the paper itself.

### 1.4 MD-PIBT [5] (the baseline studied)
* **[P]** MD-PIBT searches over an *Agent Dependency Graph*. It allows one agent to bump several agents (hyperparameter C; C=1 recovers PIBT/EPIBT). It needs *soft* dependencies in addition to the hard ones. It reports scaling to 10,000 homogeneous agents under several kinodynamic constraints and large gains over PIBT/EPIBT with large agents.
* **[P] (extract)** "MD-PIBT recursively unplans all child agents of a planned agent" when that agent is replanned.
* **[R] Replan request.** When an agent fails, it asks one parent to replan (`parent_selection_strat`, default `"10"`).
  * Within the replan budget it uses the last-added parent (`pop`).
  * Otherwise it uses the first parent (`popleft`), clears all parents, and forces the failing agent onto its safe path.
* **[R] Subtree invalidation.** `clear_subtree` invalidates the parent's full hard-descendant subtree **before** the parent replans, and converts soft edges into the parent into hard edges.
* **[R] No preservation upstream.** The upstream code has no mechanism that preserves or restores the cleared paths.
* **[R] No conflict-driven parent choice.** Parent selection is structural (last / random / first). It is **not** based on the conflict that caused the failure.
* **[I]** The README's running example (steps 7–8) shows the motivating case: after C replans, F is no longer in the graph. Nothing in the paper or README discusses the cost of recomputing still-valid descendants.
  * This is the gap our Stage 4 work targeted.
  * Whether the paper's text says more about wasted work could not be checked (arXiv not reachable).

### 1.5 Other PIBT developments (2023–2026)
* **[P]** Recent PIBT-family work in this period:
  * Okumura & Nagai [6]: lightweight preference construction (tie-breaking) for PIBT.
  * Guidance / traffic-flow methods [12]: steer PIBT-style planners away from congestion.
  * WPPL [10]: PIBT for w steps followed by parallel MAPF-LNS refinement; won the 2023 League of Robot Runners [11].
  * LaCAM / LaCAM* [7, 8]: PIBT as a successor generator inside a complete two-level search.
* **[I]** All of these change *what* PIBT searches for, or wrap PIBT in an outer search. None was found to address plan preservation inside PIBT's backtracking.

---

## 2. Dependency- and priority-based replanning

### 2.1 PBS [16] and GPBS [17]
* **[P] (extract)** When PBS adds a priority pair, `UpdatePlan` replans agent *i* to avoid higher-priority agents. It then topologically sorts *i* and all lower-priority agents *j*, **replanning a lower-priority agent only if its current path violates the ordering** (collides with a higher-priority path).
  * "Agents that do not appear on this list maintain their original plans" (extract from a later description).
* **[I] This is the closest published mechanism to our restoration.**
  * PBS **keeps** the existing path of every lower-priority dependant that is still collision-free against the updated higher-priority paths. It visits dependants in topological (priority) order and replans only the ones that now conflict.
  * Our R1 (no conflict with current reservations) plus sequence-order processing (Lemma 2.2) and R4 (stash-time parents planned) is the same idea in a different search:
    * MD-PIBT's greedy, bounded-bump backtracking over a hard/soft dependency graph, with safe paths;
    * not a best-first search over priority orderings.
  * Differences:
    * PBS's invariant is a total consistency check on a fixed partial order.
    * MD-PIBT additionally has queue membership, safe-path reservations, bump limits and forced waits. These created the liveness failure we observed (orphans) and required R5.
* **[P]** GPBS [17] adds partial expansions, target reasoning, induced constraints and soft restarts to PBS. Details of plan retention were not verified.

### 2.2 Online / lifelong prioritised replanning
* **[P]** Online MAPF [20]: new agents appear over time. The extract describes "Replan Single" as prioritised planning for arriving agents and "Replan All" as replanning everyone.
* **[I]** Replan Single keeps existing paths and plans only the arrivals: plan preservation at the arrival-event level.
* **[P]** exPBS / exRHCR [21] reuse **priorities** from earlier PBS solutions to warm-start later searches.
* **[P]** PUSH [14] (preprint, 2026):
  * replans only a subset of agents per timestep, with staggered windows;
  * every agent can fall back on its **existing path**, so a feasible option always exists;
  * a variant with persistent PIBT/EPIBT-like priorities lets higher-priority agents displace lower-priority ones.
* **[I]** PUSH preserves existing paths **across time**, as default/fallback plans, and is the most recent closely related lifelong work. It does not restore subtrees inside a backtracking episode, but its "existing path as fallback" overlaps conceptually with MD-PIBT safe paths plus our stash.
* **[P]** Morag et al. [15] study *fail policies* when a lifelong planner does not return in time.
* **[P]** RHCR [9] resolves collisions in a bounded window and replans every h steps.
* **[P]** WinC-MAPF / SS-CBS [13] make windowed planning complete using heuristic updates and agent independence.
* **[I]** These address liveness at the windowed / lifelong level. Our R5/I3 finding is a within-window liveness condition and is a different layer.

### 2.3 Large neighbourhood search [18, 19]
* **[P]** MAPF-LNS [18] keeps all paths except a chosen subgroup, which it replans (anytime improvement).
* **[P]** MAPF-LNS2 [19] repairs a colliding plan by repeatedly replanning subsets of colliding agents with prioritised planning.
* **[I]** LNS is "selective replanning" by design: keep everything not in the neighbourhood. It differs from ours in the trigger (heuristic neighbourhood selection versus a dependency-graph backtrack) and in purpose (quality or repair versus the cost of backtracking). It is clear prior art for the general idea of *replanning only a subset while keeping others*.

---

## 3. Incremental MAPF and reuse of planning information
* **[P]** CBS-D\*-lite [23] uses incremental single-agent search (D\* Lite) as CBS's low level, for environments that change during execution.
* **[P]** SCBS/SRSIPP [24] (preprint) keep conflict-tree and search information between online planning calls.
* **[P]** Shaoul et al. [22] reuse paths found earlier in the same CBS search as "experiences". They report that completeness and bounded suboptimality are preserved.
* **[P]** LPA\* / D\* Lite [26, 27] reuse earlier search-tree information when edge costs change.
* **[I]** Our candidate-list **cache** (Stage 4) is memoisation of a per-agent candidate set within a window. It belongs to this broad family. It is not novel, and in our Python setting it was slower (Stage 7).
* **[I]** Restoration differs from these: it reuses the **result** (a whole path) of a dependant, not search-internal data.
* **[P]** Fioravantes et al. [25] (preprint) repair schedules locally after agent malfunctions and bound the makespan increase. This is local repair as an alternative to full replanning at execution time.

---

## 4. Backtracking, backjumping and preserving assignments (CSP / TMS)
* **[P]** Conflict-directed backjumping (CBJ) [28] keeps a conflict set per variable. On failure it jumps back to the most recent variable in that set.
* **[I] CBJ is about *where* to backtrack.** It erases the intermediate assignments it jumps over.
  * Our implementation does **not** change where MD-PIBT backtracks; parent selection is unchanged.
  * So the "conflict-explanation-guided" part of the project's working title is **not implemented**. Only *preservation* is.
* **[P]** Dynamic backtracking [29] is a variant of dependency-directed backtracking with polynomial space that keeps completeness. Partial-order dynamic backtracking [30] generalises it.
* **[I] Dynamic backtracking is the closest classical analogue.** On backtracking to a culprit, it *retains* the values of the variables in between that do not depend on the culprit.
  * Our restoration goes one step further in one respect: it retains even **dependants of the replanned agent** (hard children) when their stashed path is still consistent with the new parent path. This is a value-level check (R1) rather than a justification-level one.
  * It is close to the solution-reuse view of Verfaillie & Schiex [33]: produce the new solution by local changes to the previous one. Their work reports efficiency and stability benefits compared with backtracking, heuristic repair and dynamic backtracking.
* **[P]** Stallman & Sussman [31] and Doyle's TMS [32] record why each belief holds and retract beliefs whose support is lost (dependency-directed backtracking).
* **[I] Our invariant I3 (rootedness) is analogous to well-founded support in a justification-based TMS.**
  * A restored agent must still have a live hard parent (a justification) that will be processed.
  * The v1 failure was the MD-PIBT analogue of keeping an IN node with no valid justification.
  * This analogy is mine; no cited paper discusses MD-PIBT.
* **[P]** Plan stability [34] compares replanning from scratch with repairing an existing plan. The authors report that repair achieved more stability and was often more efficient.

---

## 5. Synthesis for the five questions in the Stage 8 brief

| Question | Prior work that already does it | Evidence |
|---|---|---|
| Preserve valid agent plans after another agent replans | PBS `UpdatePlan` (keeps non-conflicting lower-priority paths) [16]; LNS (keeps paths outside the neighbourhood) [18, 19]; Replan Single [20]; PUSH fallback paths [14]; EPIBT operation inheritance (across steps) [4]; dynamic backtracking / DCSP solution reuse [29, 33] | [P] / [I] as noted above |
| Selectively invalidate dependency subtrees | PBS replans only conflicting lower-priority agents in topological order [16] (extract) | [P] extract + [I] |
| Reuse candidate paths or planning information | LPA\*/D\* Lite [26, 27]; CBS-D\*-lite [23]; CBS experiences [22]; exPBS priorities [21]; SCBS [24] | [P] |
| Maintain dependency consistency during restoration | PBS topological order with ordering invariant [16]; dynamic / partial-order backtracking [29, 30]; TMS justifications [32] | [P] + [I] |
| Safety and liveness together | PIBT reachability on biconnected graphs [1, 2]; Causal-PIBT reachability [3]; WinC-MAPF completeness for windowed planning [13]. **None found that addresses liveness of plan *restoration* inside a multi-dependency PIBT backtrack.** | [P]; the last sentence is absence from a limited search |

**Main finding of the review [I].**
* The *principle* of selective restoration is well established: keep a dependant's plan if it is still consistent after its parent changes, and process dependants in dependency order. It appears in PBS, in CSP backtracking and solution reuse, and in plan repair.
* What we did not find in the literature is:
  1. its instantiation inside MD-PIBT's multi-dependency backtracking (safe paths, bump bound, hard/soft edges, queue);
  2. the specific observation that a naive instantiation breaks MD-PIBT's within-window liveness, and that a rootedness condition (R5/I3) restores it, empirically, with no proof.

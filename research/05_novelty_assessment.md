# Stage 8b: Novelty assessment of selective restoration for MD-PIBT

Inputs:
* `01_formal_preservation_conditions.md`: R0–R5, invariants I0–I3, the theorem;
* `03_STAGE7_controlled_study.md`: results, commit db527f9, unchanged;
* `04_literature_review.md`;
* `07_references.md`.

Labels: [P] published claim, [R] repository fact, [I] my interpretation.

## 1. What our mechanism is, stated precisely [R]

When MD-PIBT is about to clear a parent's hard subtree, the variant does the following:
1. **Stash.** Record each cleared descendant's path, its sequence position and its stash-time hard parents.
2. **Replan the parent.** Leave the upstream logic otherwise unchanged:
   * same parent selection;
   * same `clear_subtree`;
   * same queue.
3. **Restore pass.** After the triggering parent is accepted, try each stashed agent in sequence order. Restore its path (re-insert reservations and the dependency edge) only if all of R0–R5 hold:

| Condition | Role | Type |
|---|---|---|
| R0 | Not replanned meanwhile; not forced | stale-entry guard |
| R1 | No vertex or swap conflict with the whole current reservation table | **safety** |
| R2 | Same upstream search constraints (protected safe paths) | fidelity |
| R3 | Same bump bound | fidelity |
| R4 | Every stash-time hard parent is planned now | dependency consistency |
| R5 | The agent is currently queued, i.e. upstream would replan it itself | **liveness** (added after S1) |

* **Theorem (01 §3).** R0 and R1 preserve I0–I2, so restored windows remain collision-free. The proof argument is in 01 §3; the independent validator found every solution valid.
* **Liveness for R0–R5 is observed, not proven:** 0 failures in 200 stress runs.
* **What is not in the mechanism:** the conflict explanation does not choose *which* parent replans.

## 2. Comparison of R0–R5 with related mechanisms [I]

| Our element | Closest prior element | Same? | Difference |
|---|---|---|---|
| Keep a dependant's path if still conflict-free against new higher-priority paths (R1) | PBS `UpdatePlan`: replan lower-priority agent only if its path collides [16] | **Essentially the same principle** | PBS evaluates in a best-first search over priority orders. Ours operates inside a greedy bounded-bump PIBT backtrack, where the dependants were *already invalidated* by upstream and are restored afterwards. |
| Process in dependency / sequence order; restore only if parents are planned (Lemma 2.2, R4) | PBS topological sort over *i* and lower-priority agents [16]; ordering in partial-order dynamic backtracking [30] | Same idea | Ours uses the upstream sequence order and stash-time parents; one pass suffices (Lemma 2.2). |
| Retain still-consistent assignments after backtracking | Dynamic backtracking [29]; DCSP solution reuse [33]; plan repair [34] | Same principle | Ours also retains **dependants of the culprit** via a value-level check, not only independent intermediates. Value-level reuse with a consistency check is what [33] does. |
| Fidelity conditions R2/R3 (restored path must be acceptable to the base planner's own search) | Not found as such | Plausibly specific | This is an engineering requirement of MD-PIBT's acceptance predicate (safe-path protection, bump bound), not a new concept. |
| R5 / I3 rootedness (only restore queued agents, so every planned non-root agent has a live hard parent) | TMS well-founded justification [32]; PIBT-family reachability arguments [1–3] | Analogous, not identical | Not found in MAPF literature. Its necessity was discovered empirically: v1 failed in 21/100 stress runs. Its sufficiency for liveness is **not proven**. |
| Candidate-list cache | LPA\*/D\* Lite, CBS experiences, memoisation [22, 26, 27] | Same family | Standard memoisation. It made the Python code slower. **No novelty.** |
| Conflict-explanation-guided parent selection (working title) | CBJ [28] | — | **Not implemented.** No claim can be made. |

Conclusion of the comparison:
* The *selection rule* (R1 + ordering + parents planned) is substantially the PBS / dynamic-backtracking idea transplanted.
* "Implemented differently" (stash-then-restore after upstream eager clearing, rather than lazy non-invalidation) is not by itself a contribution.
* The only element not found in prior work is the **liveness interaction specific to MD-PIBT's queue and safe-path semantics (R5/I3)**. That is currently an empirical observation with a diagnosis, not a theorem.

## 3. Honest analysis of the experimental findings (Stage 7, unchanged)

1. **No benefit at `max_bump_agents=1` (the standard setting).**
   * Restoration never acts: 0 invalidated planned agents in 100 runs, and solutions are identical in 100/100.
   * It costs +1.5% runtime, CI [1.002, 1.028].
   * [I] This is expected. With one bump per path, the dependency graph is a chain and subtrees are trivial, as in PIBT/EPIBT. **So the mechanism has no effect in the configuration MD-PIBT reduces to for PIBT/EPIBT.**
2. **51.5% of stashed plans were restored** (stress, B=1000): 24,910 of 48,359.
   * The largest rejection reason is R5 (15,794): the agents were not queued, so upstream would never have replanned them.
   * [I] Many "saved" plans therefore belong to agents whose invalidation upstream already handles by dropping them from the graph. They are not wasted searches avoided.
3. **About 2.8% fewer candidate evaluations** on identical inputs (S2, orig driver): ×0.972 [0.957, 0.988].
   * ×0.931 in the 677/6,290 windows where restoration acted.
   * With the restore driver, the CI includes 1: ×0.982 [0.959, 1.006].
   * This is a small, real reduction in search work, measured causally.
4. **No runtime improvement.** S3 serial: ×1.022 [0.992, 1.061], not significant.
   * Success 51 vs 48 (p=0.45), flowtime and makespan not significant.
   * End-to-end effort reductions (−8.8% evaluations, −11% replan requests) are confounded by trajectory divergence and are **not** claimed.
5. **R5 eliminated observed liveness failures:** 0/200 rooted stress runs, against 42/200 for v1 cascade.
   * The fix was chosen after seeing data and evaluated on a fresh run. It is not a proof.
6. **The cache was slower:** ×1.169 standard, ×1.123 stress.
   * It triggered 1,479 vs 71 GC collections, but with GC off it was still no faster (gc_probe).
   * Memoisation in this Python code costs more than recomputing candidates.

**Limitations that bound every statement above.**
* `max_bump_agents=1000` is a stress setting, not a recommended parameterisation; no intermediate values were run.
* There are no large-agent (`MDPIBT_bigagents`) runs, which is where [5] reports MD-PIBT's main advantage.
* There are no lifelong C++ runs and no runs at 10k agents.
* All results use one Python implementation, window 3 and 3 maps.
* Search-work savings may translate differently in C++. This is untested.

## 4. Novelty comparison table

| Existing method | Its replanning mechanism | Preserves existing plans? | How it handles dependencies | How our approach differs | Citation |
|---|---|---|---|---|---|
| PIBT | Per-step priority inheritance; depth-first backtracking along a single inheritance chain | No plans to preserve within a step (chain, one vertex per agent) | Implicit linked list of inheritance | Ours needs tree-shaped (multi-parent) dependencies; it reduces to a no-op at C=1, as observed | [1, 2] |
| EPIBT | Multi-action operations; revisiting within a step; operation inheritance across steps | **Yes, across steps** (inherits the previous step's operation); no within-step restoration | PIBT-style chain; each path pushes ≤1 agent (extract) | Ours preserves *within* a backtracking episode, for multi-dependency subtrees | [4] |
| MD-PIBT (baseline) | Replan request to one parent; recursively unplans that parent's hard subtree before replanning | **No** [R]; [P extract] "recursively unplans all child agents" | Agent Dependency Graph with hard/soft edges; bump bound C | Ours stashes the subtree and restores members satisfying R0–R5 after the parent replans; the upstream algorithm is otherwise unchanged | [5] |
| PBS / GPBS | Best-first search over priority pairs; `UpdatePlan` replans the agent and, in topological order, lower-priority agents whose paths now collide | **Yes**: non-conflicting lower-priority agents keep their paths (extract) | Explicit partial priority order; topological sort | **Same principle.** Ours applies it inside greedy MD-PIBT, with safe paths, bump bound and queue semantics, and needed R5 for liveness | [16, 17] |
| MAPF-LNS / LNS2 | Destroy-and-repair: replan a selected subgroup with PP; keep the rest | **Yes**, everything outside the neighbourhood | Neighbourhood heuristics; no dependency graph | Ours is triggered by a dependency backtrack and is exact (restore only if valid), not a heuristic neighbourhood | [18, 19] |
| Online MAPF (Replan Single) | Plan new arrivals with prioritised planning against existing paths | **Yes**, existing agents keep paths | Arrival order as priority | Different trigger (arrival vs backtrack); no subtree | [20] |
| PUSH (preprint) | Staggered subset replanning; existing path as fallback; persistent priorities | **Yes**, across time | PIBT/EPIBT-like priorities | Ours is within-window restoration after invalidation; PUSH is cross-time | [14] |
| exPBS / CBS experiences / CBS-D\*-lite / SCBS | Reuse priorities, earlier paths, or incremental search data across searches | Reuse of planning information | Varies | Ours reuses whole dependant paths inside one window; our cache resembles these and is not novel | [21–24] |
| LPA\* / D\* Lite | Repair the search tree after edge-cost changes | Reuse of search information | n/a (single agent) | Single-agent; conceptual ancestor of our cache | [26, 27] |
| CBJ | Jump back to the most recent variable in the conflict set; erase intermediate assignments | **No** (erases what it jumps over) | Conflict sets | Ours does *not* choose the backtrack target; CBJ-style parent selection is unimplemented | [28] |
| Dynamic / partial-order backtracking | Backtrack to the culprit while **retaining** independent intermediate assignments | **Yes** | Eliminating explanations (nogoods); partial order | Ours also retains dependants via a value-level check; no completeness proof | [29, 30] |
| DCSP solution reuse; plan repair | Produce the new solution by local changes to the previous one | **Yes** | Constraint / causal structure | Same principle; ours is specialised to MD-PIBT | [33, 34] |
| TMS / dependency-directed backtracking | Retract beliefs that lost justification | Keeps supported beliefs | Justification network | R5/I3 is analogous to requiring well-founded support | [31, 32] |

## 5. Conclusion: category

Options from the brief: **A** clearly novel; **B** potentially novel, needs investigation; **C** already substantially addressed.

**Verdict: C for the core idea, with a narrow residue at B.**

* **C (substantially addressed).** The core mechanism is: preserve a dependant's plan when it is still consistent after its parent replans, processing dependants in dependency order. This is established in prioritised MAPF (PBS `UpdatePlan` [16]), in CSP backtracking and solution reuse [29, 30, 33], and in plan repair [34]. Our R1 + ordering + R4 is that idea. Doing it by stash-and-restore inside MD-PIBT instead of by lazy non-invalidation is an implementation difference, not a conceptual one.
* **Narrow residue at B.** Two things were not found in the literature searched. Both are narrow:
  1. the instantiation inside MD-PIBT;
  2. the finding that naive restoration breaks MD-PIBT's within-window liveness (21/100 stress runs), with rootedness (R5/I3) as a diagnosed and empirically sufficient fix.
  * This residue would be a contribution only if it came with:
    * a proof (or a precise counterexample-backed characterisation) of when restoration preserves MD-PIBT's termination and liveness;
    * evidence that restoration matters in a setting where MD-PIBT is actually used (large agents, intermediate C, C++/lifelong).
  * Neither exists yet.
* **Not A.** On current evidence the mechanism produces a ~3% search-work reduction, no runtime gain, and no effect at the standard setting.
* **Caveat.** The search was limited (no arXiv full-text access; MD-PIBT's paper text verified only through extracts). The PBS comparison relies on an extract of `UpdatePlan` and must be checked against [16]'s Algorithm 1 before it is cited in any paper.

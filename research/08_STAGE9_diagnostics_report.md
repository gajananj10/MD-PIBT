# Stage 9 — Two no-code-change diagnostics on MD-PIBT

*Investigation 1: plan-invalidation waste. Investigation 2: parent-selection attribution.*

Status: **complete**. All 1,332 planned runs were executed and none are missing. Every number below comes from
`results/stage9/analysis/` and was produced by `tools/analyze_stage9.py` from the raw run files. Nothing is
extrapolated or estimated unless it is labelled that way.

---

## 0. Summary and answer

| question | answer (measured) |
|---|---|
| Does MD-PIBT invalidate already-planned agents at realistic `max_bump_agents`? | **At B=1 (default): never.** Point agents: 0 of 27,998 invalidated descendants had a plan. Large agents: 0 of 106,728. At B≥2 it does: 8.4–11.3 planned invalidations per 1k agent-windows for point agents, and 0.8–4.7 for large agents. |
| How much candidate-list work is discarded? | A lot, but almost all of it is the **failing agent's own list**, not other agents' plans. Evaluations spent on lists that were later discarded are 25% (B=1) to 48% (B≥2) of all evaluations for point agents, and 28–62% for large agents. Discarded work on *planned* agents is 0–4.1% (points) and 0–5.7% (large). |
| Potentially reusable work: restoring invalidated plans (REUSE-A, the Stage 4–7 idea) | **≤1.7% of evaluations** (points) and **≤2.9%** (large). It is 0 at B=1. Per-configuration medians are ≤0.44%. |
| Potentially reusable work: skipping candidates that are provably still rejected (REUSE-B, a rejection memo) | **14.9% (B=1) to 32% (B≥2) of evaluations** (points, pooled), and 10.7–23.2% (large). The distribution is heavy-tailed: per-configuration medians are 3.4% (B=1) and 9.7–11% (B≥2) for points, and 6.9–10.8% for large agents. Enumeration, not evaluation, takes about 64% (points) or 35–43% (large) of measured inner time, so evaluation savings are an upper bound on time savings. |
| Does the latest-added-parent rule choose a parent that is not involved in the observed conflict? | **Rarely.** At B=1 there is never a choice: 100% of failures have exactly one parent. At B≥2, 19–31% of failures have ≥2 parents. Among those, the selected parent is not involved while another is (M1) in 2.2–2.8% (points) and ≤0.1% (large). |
| Does another parent unlock the failing agent when the selected one does not? | Often, but mostly because that other parent is an **ancestor** of the selected one. M2clear is 13–19% (points) and 74–95% (large) of multi-parent failures, but in 63–98% of those cases the unlocking parent is an ancestor of the selected one. Restricted to non-ancestor parents, M2 is 10.4–13.4% (points) and 0–7.8% (large) of multi-parent failures. That is ≤3.6% of all failures (points) and ≤2.4% (large). |
| Sufficient motivation for a new research direction? | **Not for conflict-directed parent selection as a primary direction.** The opportunity is zero at the default B=1. At B≥2 it is mostly a backjump-*depth* effect (choosing a descendant parent when an ancestor must replan), not a wrong-sibling effect. The largest measurable inefficiency is **re-evaluating candidates whose rejection reason has not changed**. That is a nogood / conflict-set-recording problem with well-known CSP antecedents, so its novelty is weak. It is at most a narrow engineering study, and any claim would need C++ timing first (§6). |

---

## 1. Setup, constraints honoured, and verification

### 1.1 What was and was not changed

* **Upstream MD-PIBT is untouched.** `run_diagnostics.py` loads a fresh module instance from the upstream file and
  refuses to run unless its SHA-256 matches. Small: `oneshot/MD-PIBT/MDPIBT.py` = `b6087b1c…`. Large:
  `oneshot/MDPIBT_bigagents/multi_size_MDPIBT.py` = `21fbe1f5…`.
* **The selective-restoration implementation is untouched.** `src/selective_mdpibt.py`, `run_experiment.py`,
  `instrumentation.py`, `mdpibt_loader.py` and `paired_windows.py` are unchanged, and the Stage 1–8 documents are unchanged.
* **Commits d951578 (Stage 8) and db527f9 (Stage 7) are preserved.** Stage 9 is a new commit on top of d951578.
* **No conflict-directed parent selection was implemented.** The hooks only *observe* `parents.pop()` / `popleft()`.
* All new code: `src/diag_hooks.py`, `src/run_diagnostics.py`, `tools/validate_large.py`, `tools/analyze_stage9.py`,
  `tests/test_diagnostics.py` and `scripts/stage9_*.sh`.

### 1.2 How the instrumentation stays observation-only

The hooks wrap three upstream functions on a private module instance: `enumerate_all_paths_window`,
`find_best_path` and `AgentQueue.clear_subtree`. Each wrapper:

* calls the original with the original arguments and returns its result unchanged;
* runs all analysis on read-only views, or on private copies of reservation tables built with the module's own helpers;
* draws no random numbers;
* reads `agent_counters` (a `defaultdict`) only with `.get`, so no keys are created.

The two investigations are **never installed in the same run**. Each has its own runs, events and summaries.

**Empirical verification** (`analysis/verification.csv`) checks each solution matrix (sha256 of the full `.npy`)
against the un-instrumented ("plain") run of the same configuration:

| | waste == plain | parent == plain | independent validator (all modes) | plain == Stage 7 S1 original |
|---|---|---|---|---|
| small, 6 B values × 50 configs | 300/300 | 300/300 | 900/900 valid | 50/50 at B=1, 50/50 at B=1000 |
| large, 6 B values × 24 configs | 144/144 | 144/144 | 432/432 valid | n/a (not in Stage 7) |

There were 0 run errors. Other checks:

* The parent-selection prediction matched the parent that upstream actually cleared in **100% of failure events, with 0 mismatches**.
* A unit test confirms the mirrored temp table equals upstream's in >100 calls with 0 mismatches.
* All sanity counters are 0: "memo-rejected but accepted", "descendant still planned after clear" and "list changed on rebuild".

The large-agent solutions were checked by a **new independent footprint validator** (`tools/validate_large.py`). It checks:

* start positions;
* bounds and obstacles for the whole footprint;
* unit moves;
* vertex footprint overlap;
* swap conflicts (upstream semantics).

It was self-tested on a corrupted vertex conflict and an illegal move, and detected both. The point-agent solutions
used the Stage 7 validator (`tools/validate_solution.py`).

Tests: `tests/test_diagnostics.py` has 6 tests, and the full suite has 59. All pass.

### 1.3 Experimental grid (`scripts/stage9_config.sh`)

The grid has a single `max_bump_agents` axis, **B ∈ {1, 2, 4, 8, 16, 1000}**.

Shared settings:

* window 3, `max_replans` 100, `find_path_strat` EPIBT, `parent_selection_strat` "10" (upstream default);
* seed 0, with the Stage 7 controlled tie-break (`random.Random("seed|window|start|goal")`);
* each run executed in 3 modes: plain, waste and parent.

| solver | maps × agent counts | scens | maxSteps / timeLimit | configs |
|---|---|---|---|---|
| small (point agents) | random-32-32-20 {100,150,200,250}; warehouse-10-20-10-2-1 {100,150,200}; room-64-64-8 {100,200,300} (= Stage 7 S1 grid) | 1–5 | 2× / 600 s | 50 |
| large (square footprints, upstream bigagents solver) | empty-64-64 {104,208}; maze-128-128-10 {104,208}; random-128-128 {106,212}; room-128-128 {106,212} | 1–3 | 10× / 6000 s | 24 |

Plain success counts:

| B | 1 | 2 | 4 | 8 | 16 | 1000 |
|---|---|---|---|---|---|---|
| small (/50) | 30 | 27 | 27 | 24 | 24 | 24 |
| large (/24) | 19 | 21 | 23 | 23 | 22 | 22 |

Failed runs ran until maxSteps. They are included in every count because their wasted work is real work.

### 1.4 A structural fact that corrects Stage 7's terminology

With window w, a candidate path can bump at most one vertex owner and one swap owner per step. For point agents
with w=3 that is **at most 6 agents**, so for point agents **B ≥ 6 is equivalent to unbounded**. The measurements confirm this:

* **Small agents:** B=8, 16 and 1000 produce **identical solution hashes in 50/50 configurations**, and identical counters.
* **Large agents:** larger footprints allow more bumps, but B=16 and 1000 are identical in 24/24 configurations.

Consequently the Stage 7 "stress" setting B=1000 was really the *unbounded* setting, and B=8/16 add nothing over
it for point agents. The Stage 7 report's conclusions are unchanged, but "stress test" should be read as
"unbounded bump".

### 1.5 Statistics

* Pooled values are **ratios of sums** over all runs at a given B.
* 95% CIs come from a **cluster bootstrap over configurations** (2,000 resamples, seed 12345).
* Pooled values are dominated by congested configurations, so **per-configuration medians and IQRs** are reported alongside them.
* Timing is indicative only: runs were executed 4-way parallel on a shared 4-CPU container.

---

## 2. Investigation 1 — plan-invalidation waste

### 2.1 Events and what is "discarded"

A **clear event** is one call to upstream `clear_subtree(p)`. A failing agent a triggers it in two cases:

* the **replan branch**: `p = parents.pop()`, the latest-added parent;
* the **fallback branch**: `popleft()` for every parent, after which a is forced onto its safe path.

`clear_subtree(p)` recursively visits p's hard-edge descendants. For each one d:

* it removes d's committed path, if any;
* it resets `d.all_paths = []` and `d.path_attempts = 0`.

The failing agent is itself a hard child of p, so **its own candidate list is always discarded**, and its next
call rebuilds and rescans from index 0. The root p keeps its list and `path_attempts`, and resumes after its last
accepted index.

Per clear event and per descendant d, the hooks record (see the `WasteDiag` docstring):

* `inv_desc`: invalidated descendants, split into **planned** (d had a committed path), **trigger** (d is the failing agent) and **other** (unplanned);
* `disc_lists`: candidate lists discarded;
* `disc_evals_*`: evaluations already spent on those lists;
* the **fate** of every invalidated plan, found by following d until it is planned again:
  * `replanned_same`: the same path is chosen again;
  * `replanned_diff`: a different path is chosen;
  * `forced`: d is forced onto its safe path;
  * `reinvalidated`: d is invalidated again before replanning;
  * `unreplanned`: the window ends first.

### 2.2 REUSE-A: restoration (the Stage 4–7 idea)

For each invalidated plan, the hook checks whether d's **old path would be acceptable** at d's **first replanning
call**. The check is upstream's exact acceptance predicate in the live state at that moment:

* no collision with reservations;
* no collision with the temp table (protected safe paths);
* bumped unplanned agents ≤ B.

If it is acceptable, all evaluations and list builds that d spends between invalidation and its re-acceptance are
counted as potentially reusable: an ideal restoration would have kept the old plan.

This is an *optimistic* bound. It ignores the fact that restoring d changes what other agents see. "All redo work"
(every evaluation by every invalidated planned agent until it is replanned) is also reported as a looser upper bound.

### 2.3 REUSE-B: rejection memo (skip candidates provably still rejected)

When d's list is discarded, the hook records each candidate c in the already-scanned prefix, evaluated in the
pre-clear state at d's own window start position:

* R(c): the planned agents whose committed path collides with c (vertex or swap, using the module's own `check_path_collision`), together with each such agent's **plan version**;
* T(c): the unplanned agents whose **protected safe path** collides with c, together with that safe path.

A per-agent plan version increments on every assignment, forced fallback and clear.

On d's first call after the list is rebuilt, each evaluated index i is checked. **Memo-rejected** means at least one of:

* some b ∈ R(c_i) is still planned with an unchanged version;
* some t ∈ T(c_i) is still in the current call's protected set with an identical safe path.

**Soundness argument.**

1. Within a window, start positions are fixed, and the rebuilt list is identical to the discarded one. The
   controlled tie-break makes the rebuild deterministic: the "list changed on rebuild" counter is 0 in every run.
2. Collision between two paths depends only on those two paths and their start positions.
3. An unchanged version means an unchanged committed path, so a collision with b's reserved path still exists.
4. A t that is still protected with the same safe path is still in the temp table and still collides.
5. Upstream rejects any candidate with a reservation or temp collision before considering the bump bound.

Hence every memo-rejected candidate *must* be rejected again, and skipping it cannot change any decision. The
empirical check "memo-rejected but accepted" is **0 in every run**. The converse is not claimed: some candidates the
memo cannot prove rejected are also rejected again, so REUSE-B is a **lower bound** on the redundant re-evaluations
that a sound memo could skip.

The cost of storing and checking the memo is **not** counted. Section 2.4 explains why this matters.

Scope note (the "report §2.4" referenced in the code): for descendants other than the failing agent, the memo is
built in the failing call's pre-clear state, using that agent's own start position and its own temp table
(rebuilt with the same rule as upstream). The validity check at rescan time uses the *rescan* call's live state,
which is what makes the count sound.

### 2.4 Results — point agents (pooled, 95% CI)

| B | 1 | 2 | 4 | 8 = 16 = 1000 |
|---|---|---|---|---|
| clear events / 1k agent-windows | 15.5 | 40.8 | 40.6 | 38.8 |
| invalidated descendants | 27,998 | 114,004 | 129,086 | 124,078 |
| … of which had a plan | **0** | 15,285 | 20,998 | 20,255 |
| … of which the failing agent | 27,998 | 74,619 | 75,108 | 72,557 |
| planned invalidations / 1k agent-windows | **0** | 8.4 | 11.3 | 10.8 |
| discarded evals on planned agents, % of all evals | 0 | 3.2 [2.3, 3.8] | 4.1 [3.3, 4.7] | 4.1 [3.1, 4.7] |
| discarded evals on the failing agent, % | 25.2 [19.6, 29.1] | 44.6 [35.9, 50.5] | 42.9 [36.1, 47.0] | 42.5 [35.9, 46.9] |
| discarded evals, all, % | 25.2 [19.9, 28.9] | 47.8 [38.2, 54.2] | 47.0 [39.8, 51.6] | 46.6 [39.4, 51.7] |
| fate of planned invalidations: re-planned / old path acceptable / same path chosen | – | 14,299 / 8,346 / 6,136 | 19,729 / 11,822 / 8,593 | 19,185 / 11,213 / 8,001 |
| forced / unreplanned / re-invalidated | – | 17 / 969 / 0 | 14 / 1,255 / 0 | 17 / 1,053 / 0 |
| **REUSE-A**, % evals | **0** | 1.3 [1.0, 1.6] | 1.7 [1.4, 2.0] | 1.6 [1.3, 1.9] |
| REUSE-A, % list builds | 0 | 0.4 [0.2, 0.6] | 0.6 [0.4, 0.8] | 0.5 [0.3, 0.8] |
| all redo work of invalidated plans (loose upper bound), % evals | 0 | 7.5 [5.2, 9.3] | 9.4 [7.1, 10.9] | 9.2 [6.8, 11.1] |
| evaluations in first rescans, % | 16.8 [13.2, 19.3] | 37.3 [29.1, 42.7] | 37.0 [31.2, 40.8] | 36.8 [30.7, 40.9] |
| **REUSE-B**, % evals | **14.9 [11.6, 17.1]** | **32.0 [25.3, 36.5]** | **31.0 [25.9, 34.1]** | **30.9 [25.6, 34.3]** |
| REUSE-B, failing agent only | 14.9 | 30.2 | 28.9 | 28.8 |
| rescan list rebuilds, % of builds | 1.2 | 4.2 | 4.5 | 4.3 |
| enumeration share of inner time (indicative) | 64.8% | 64.0% | 64.0% | 64.2% |

Per-configuration distribution of REUSE-B (`analysis/waste_per_map.csv`):

| B | median | IQR | max |
|---|---|---|---|
| 1 | 3.4% | 2.0–16.6% | 30.1% |
| 2 | 9.7% | 3.5–32.0% | 47.4% |
| 4 | 10.5% | 3.3–30.6% | 45.1% |
| ≥8 | 11.0% | 3.4–32.7% | 48.8% |

REUSE-A per configuration has a median of ≤0.44% and a maximum of 3.5%.

Per map, REUSE-B pooled (median):

| map | B=1 | B≥2 |
|---|---|---|
| random-32-32-20 | 20.0% (9.0%) | 37.6–37.9% (26–27.5%) |
| room-64-64-8 | 16.8% (15.6%) | 33.3–35.1% (23–28%) |
| warehouse-10-20-10-2-1 | 2.5% (2.1%) | 5.7–6.1% (4.0–5.7%) |

### 2.5 Results — large agents (pooled, 95% CI)

| B | 1 | 2 | 4 | 8 | 16 = 1000 |
|---|---|---|---|---|---|
| clear events / 1k agent-windows | 31.4 | 15.1 | 8.3 | 7.7 | 6.9 |
| invalidated descendants | 106,728 | 34,881 | 14,225 | 14,566 | 14,822 |
| … of which had a plan | **0** | 7,761 | 1,063 | 1,215 | 1,316 |
| planned invalidations / 1k agent-windows | **0** | 4.7 | 0.8 | 0.8 | 0.8 |
| discarded evals on planned agents, % | 0 | 5.7 [0.3, 11.7] | 0.9 | 1.1 | 1.2 |
| discarded evals, all, % | 62.1 [17.3, 75.5] | 46.9 [19.8, 67.8] | 31.9 [22.6, 39.8] | 30.1 [21.4, 38.8] | 28.0 [21.1, 35.2] |
| **REUSE-A**, % evals | **0** | 2.9 [0.1, 5.9] | 0.3 | 0.4 | 0.4 |
| all redo work (upper bound), % | 0 | 4.3 | 0.8 | 1.3 | 1.4 |
| **REUSE-B**, % evals | **10.7 [8.1, 12.7]** | 21.6 [13.2, 29.4] | 23.2 [14.6, 31.2] | 22.0 [13.1, 31.0] | 20.4 [13.4, 27.3] |
| REUSE-B per-config median (IQR) | 6.9% (3.0–12.6) | 8.4% (2.9–20.0) | 10.8% (2.9–22.5) | 8.3% (3.8–20.9) | 8.3% (3.8–22.4) |
| enumeration share of inner time (indicative) | 35.2% | 41.3% | 43.1% | 42.9% | 42.8% |

Large-agent pooled values are dominated by single configurations, as the wide CIs show:

* **maze-128-128-10 at B=1** contributes 99,793 of all 106,728 clear events.
* **empty-64-64 at B=2** contributes 19,705 of all 24,799 clear events.

Per map, REUSE-B pooled at B=1 and B≥4:

| map | B=1 | B≥4 |
|---|---|---|
| empty-64-64 | 14.5% | 27–36.5% |
| maze-128-128-10 | 10.2% | 11–12.6% |
| random-128-128 | 6.7% | 3.5% |
| room-128-128 | 10.8% | 22–23% |

The REUSE-A per-configuration maximum is 9.4%, from one configuration at B=2. The median is ≤0.05%.

### 2.6 Interpretation (Investigation 1)

1. **At the default B=1, nothing that was planned is ever invalidated**, for point or large agents. At B=1 an
   agent can bump at most one agent, so the subtree below any parent contains only unplanned agents. The Stage 4–7
   restoration idea therefore has **zero opportunity at the default setting**, by measurement and not only by argument.
2. At B≥2, planned agents are invalidated (up to 11 per 1k agent-windows), but restoring them could save at most
   **1.3–1.7% (points) / 0.3–2.9% (large)** of evaluations. In about 40–42% of cases (point agents) the old plan is already unacceptable
   when the agent is replanned (point agents, B=4: 11,822 of 19,729 re-planned plans were still acceptable). This
   agrees with the Stage 7 controlled study, which found no improvement from restoration.
3. The large discarded fraction (25–62%) is almost entirely **the failing agent's own list**: the agent rescans its
   list from index 0 after every backtrack. Of those rescans, the share that is provably redundant (REUSE-B) is large
   when pooled. It is concentrated in congested open/room maps and small in warehouse and random-128 maps.
4. **Evaluation is not the main cost.** In the Python implementation, list enumeration takes about 64% (point agents)
   or 35–43% (large agents) of inner time. Rebuilding the rescan lists is only 1–4.5% of builds, so a rejection memo
   saves evaluation time but almost no enumeration time. A memo also has its own costs:
   * storage: one (R, T) blocker set per scanned candidate;
   * checks at rescan.

   The REUSE-B percentages are therefore **upper bounds on attainable runtime savings**, not estimates of them.

---

## 3. Investigation 2 — parent-selection attribution

### 3.1 What is instrumented

The strategy is upstream `parent_selection_strat = "10"`. For a failing agent a with hard parents P (the
`parents` deque):

* **replan branch** (a's counter < `max_replans` and l2h): `p = parents.pop()`, the most recently added parent, then `clear_subtree(p)`;
* **fallback branch**: every parent is cleared with `popleft()`, then a is forced onto its safe path.

The hook *predicts* the selected parent before upstream acts, then verifies the prediction against the first
`clear_subtree` call that follows. It matched in **100% of events (0 mismatches)**. Upstream's
`pdb.set_trace()` for a failing agent with no parent was trapped as an error; it never fired.

### 3.2 Conflict attribution rule (based on actual paths and reservations)

A parent is **not** treated as responsible merely because it is in the dependency graph. Attribution uses only
the paths and tables that upstream's acceptance test actually reads.

Let **S** be the candidates the failing call **actually evaluated**: indices `path_attempts` … `len(all_paths)−1`
of a's candidate list. For each c ∈ S, using the live state of that call:

* **R(c)**: the planned agents whose *committed path* in the reservation table collides with c, by vertex or swap.
  This uses the module's own `check_path_collision` with a's start position.
* **T(c)**: the unplanned agents whose *protected safe path* (upstream's temp table for this call) collides with c.
  The temp table is rebuilt with upstream's rule and iteration order; a unit test checks it is identical.
* If R(c) = T(c) = ∅, then c was rejected by the **bump bound** (more than B unplanned safe-path colliders).

**Observed attribution**, per parent p ∈ P:

* **involved(p)** ⇔ p ∈ R(c) for some c ∈ S. p's actual path blocked at least one candidate the agent tried.
* **sole(p)** ⇔ R(c) ∪ T(c) = {p} for some c ∈ S. p alone blocked a candidate.

**Counterfactual attribution**, per parent p. Each is tested on a's *full* candidate list with upstream's exact
acceptance predicate (reservations, then temp, then bump bound):

* **unlock_clear(p)**: is some candidate acceptable in the state upstream's `clear_subtree(p)` would create (p and
  all its hard descendants unplanned, with the temp table recomputed)? This asks whether choosing p lets a succeed
  on its next try, other agents being unchanged.
* **unlock_path(p)**: the same question with only p's own path removed.
* **anc_of_sel(p)**: the selected parent is a hard descendant of p. Clearing p then also clears the selected parent.

Rejection-category shares are computed over all scanned candidates. Each candidate falls into exactly one category:

* rejected by a parent path;
* rejected by non-parent planned paths only;
* rejected by protected safe paths only;
* rejected by a mix of non-parent sources;
* rejected by the bump bound.

### 3.3 Mis-selection metrics (only defined when |P| ≥ 2)

| metric | definition |
|---|---|
| **M1** | the selected parent is not involved and another parent is involved |
| **Msole** | the selected parent is never a sole blocker and another parent is |
| **M2clear** | unlock_clear(selected) is false and unlock_clear(another) is true |
| **M2clear_nonancestor** | as M2clear, but the other parent is not an ancestor of the selected one |
| **M2path** | unlock_path(selected) is false and unlock_path(another) is true |

**Chains**: consecutive failures of the same agent within one window, until it is planned, forced or the window
ends. The chain cost is the number of failures and the evaluations of *all* agents in between.

### 3.4 Results — point agents

| B | 1 | 2 | 4 | 8 = 16 = 1000 |
|---|---|---|---|---|
| failed attempts | 27,998 | 74,605 | 75,090 | 72,547 |
| replan / fallback | 27,952 / 46 | 74,386 / 219 | 74,922 / 168 | 72,391 / 156 |
| parents 1 / 2 / 3 / 4+ | 27,998 / 0 / 0 / 0 | 60,509 / 12,813 / 1,212 / 71 | 55,381 / 15,647 / 3,552 / 510 | 52,837 / 15,404 / 3,665 / 641 |
| **multi-parent share** | **0%** | 18.9% | 26.2% | 27.2% |
| rejected by a parent path, % of scanned | 37.9 | 37.9 | 40.7 | 40.7 |
| rejected by non-parent planned only | 22.4 | 39.1 | 36.9 | 37.0 |
| rejected by protected safe path only | 26.7 | 12.4 | 12.9 | 12.4 |
| rejected by mixed non-parent | 12.9 | 10.6 | 9.6 | 9.8 |
| rejected by bump bound | 0.2 | 0.0 | 0.0 | 0.0 |
| single parent: involved / not involved | 95.9 / 4.1 | 96.6 / 3.4 | 97.2 / 2.8 | 97.1 / 2.9 |
| multi: selected involved / another involved | n/a | 93.3 / 92.4 | 94.5 / 94.2 | 93.9 / 93.6 |
| **multi M1** | n/a | **2.8 [2.2, 3.7]** | **2.2 [1.7, 2.9]** | **2.7 [2.0, 3.5]** |
| multi: no parent involved | n/a | 3.9 | 3.2 | 3.4 |
| multi: selected is a sole blocker / **Msole** | n/a | 73.7 / 18.6 | 70.7 / 23.2 | 68.5 / 25.1 |
| multi: unlock_clear selected / another | n/a | 86.5 / 93.9 | 83.0 / 94.8 | 81.2 / 94.2 |
| **multi M2clear** | n/a | 13.4 [12.3, 14.6] | 17.0 [15.9, 18.5] | 18.8 [16.3, 21.2] |
| … unlocking other parent is an ancestor of the selected one | n/a | 63.0 | 67.7 | 67.0 |
| **M2clear_nonancestor** | n/a | **10.4 [9.5, 11.5]** | **12.0 [11.1, 12.9]** | **13.4 [11.6, 15.0]** |
| **M2path** | n/a | 14.1 | 18.0 | 19.7 |
| multi: no parent unlocks by path | n/a | 0.0 | 0.0 | 0.0 |

Notes on reading the table:

* The ancestor row is a % of M2clear events. M1, Msole, M2 and the unlock rows are % of multi-parent failures.
* As a share of **all** failures, M2clear_nonancestor is about 2.0% (B=2), 3.1% (B=4) and 3.6% (B≥8).

**Predictive validity of the counterfactual** (`analysis/parent_next_attempt.csv`): P(the same agent's next attempt fails).

| B | multi, selected does **not** unlock (clear) | multi, selected unlocks | single parent |
|---|---|---|---|
| 2 | 0.948 (1,790 / 1,889) | 0.500 | 0.721 |
| 4 | 0.943 | 0.517 | 0.730 |
| ≥8 | 0.949 | 0.508 | 0.730 |

**Chain cost (confounded; see §5):**

| B | chains | mean failures / chain | chains whose first failure is multi-parent & M2clear: n, mean failures | first failure multi-parent, no M2clear: mean failures | "excess" failures in M2clear-first chains, % of all failures |
|---|---|---|---|---|---|
| 1 | 12,583 | 2.23 | 0, – | – | 0 |
| 2 | 26,442 | 2.82 | 382, 5.37 | 2.05 | 1.7% |
| 4 | 26,296 | 2.86 | 668, 5.20 | 2.18 | 2.7% |
| ≥8 | 25,438 | 2.85 | 714, 5.29 | 2.12 | 3.1% |

### 3.5 Results — large agents

| B | 1 | 2 | 4 | 8 | 16 = 1000 |
|---|---|---|---|---|---|
| failed attempts | 106,728 | 24,798 | 11,492 | 11,425 | 11,489 |
| **multi-parent share** | **0%** | 27.4 [9.8, 32.1] | 27.3 | 30.6 | 30.4 |
| rejected by a parent path, % | 95.0 | 83.7 | 66.5 | 69.8 | 69.6 |
| rejected by protected safe path only | 3.1 | 14.6 | 30.2 | 26.8 | 27.4 |
| rejected by non-parent planned only | 0.4 | 0.6 | 1.9 | 2.4 | 2.1 |
| single: selected involved | 98.9 | 99.9 | 99.7 | 99.7 | 99.7 |
| multi: selected / another involved | n/a | 99.9 / 99.8 | 99.7 / 99.5 | 99.2 / 99.1 | 99.3 / 99.4 |
| **multi M1** | n/a | **0.0** | **0.1** | **0.1** | **0.1** |
| multi: selected sole / Msole | n/a | 4.4 / 79.1 [7.0, 95.9] | 15.6 / 15.0 | 12.1 / 15.1 | 15.0 / 13.0 |
| multi: unlock_clear selected / another | n/a | 3.5 / 97.9 | 15.2 / 87.7 | 14.3 / 94.2 | 16.8 / 96.3 |
| **multi M2clear** | n/a | 94.5 [69.5, 98.9] | 73.5 | 81.0 | 80.5 |
| … other parent is an ancestor of the selected one | n/a | 97.9 | 81.1 | 92.0 | 93.0 |
| **M2clear_nonancestor** | n/a | **0.0** | **4.9 [0.8, 10.8]** | **7.8 [2.7, 12.3]** | **7.8 [2.7, 12.6]** |
| **M2path** | n/a | 78.4 [6.6, 95.1] | 14.1 | 14.8 | 12.7 |
| multi: no parent unlocks by path alone | n/a | 18.2 | 71.3 | 71.7 | 71.2 |

P(next attempt fails):

* multi-parent, selected does not unlock: **≈1.00**. At B=2 that is 6,557 of 6,557. At B≥4 it is 0.998–1.000.
* multi-parent, selected unlocks: 0.67–0.73.
* single parent: 0.90–0.96.

Chains: mean failures per chain are 8.6 / 10.0 / 7.1 / 6.7 / 6.4. Chains whose first failure is multi-parent with
M2clear are few: 165 / 35 / 39 / 40 chains at B = 2 / 4 / 8 / 16. They are long, averaging 15.4 / 35.5 / 40.6 / 43.1
failures, compared with 3.7–6.2 for other multi-parent-first chains. Their "excess" failures are 6.1 / 9.2 / 12.6 / 13.7%
of all failures, which is confounded (§5).

### 3.6 An additional observation

In **every** single-parent failure, for both solvers and all B (for example 27,998 of 27,998 and 106,728 of
106,728 at B=1), removing that parent's path alone makes a candidate acceptable. This holds even in the 0.3–4%
of single-parent events where the parent did not block any of the scanned candidates S. In those events the
unlocking candidate lies in the already-skipped prefix of the list.

A plausible explanation, not proven here: a's hard parents are exactly the agents whose committed paths displaced
a's safe path. Safe paths are mutually consistent, so once every parent is removed, a's safe path is acceptable.
This explanation would also account for three other results:

* the "no parent unlocks by path" share is ≈0% for point agents;
* for large agents with ≥2 parents, removing a single path is often insufficient (71%);
* **choosing an ancestor** works, because clearing it removes several parents at once.

### 3.7 Interpretation (Investigation 2)

1. **At the default B=1, parent selection involves no choice.** All 134,726 failures across both solvers had
   exactly one parent, and that parent is always sufficient (§3.6). Any parent-selection improvement therefore has
   **zero opportunity at the default setting**.
2. At B≥2, the **observed-conflict view (M1) shows that the latest-added-parent rule almost always picks a parent
   whose path really blocks the agent**. M1 is 2.2–2.8% of multi-parent failures for points and ≤0.1% for large agents.
3. The **counterfactual view (M2clear) shows a large effect for large agents (74–95%)**, but it is overwhelmingly
   the case that the unlocking parent is an **ancestor** of the selected one: 63–68% of M2clear (points) and 81–98%
   (large). Clearing the ancestor also clears the selected parent and other parents. This is a statement about
   **backjump depth**: one-level backtracking is insufficient when several parents jointly block. It does not show
   that a wrong sibling was chosen. Non-ancestor mis-selection is 10–13% (points) and 0–8% (large) of multi-parent failures.
4. The counterfactual is predictive. When the selected parent does not unlock, the agent's next attempt fails
   94–95% (points) and ≈100% (large) of the time, against ~50% and ~70% when it does. This suggests a cheap
   pre-check such as "will clearing p let a succeed?" could avoid futile one-level backtracks. Such a check is
   essentially conflict-directed backjumping (Prosser 1993, reference [28] in `07_references.md`; nogoods: [29, 30]).

---

## 4. Figures

* `results/stage9/analysis/figures/waste_vs_bump.png`: discarded evaluations, REUSE-A and REUSE-B against B, for both solvers.
* `results/stage9/analysis/figures/parent_vs_bump.png`: multi-parent share, M1, M2clear_nonancestor and M2path against B, for both solvers.

---

## 5. Limitations

* **Python implementation only.** The upstream repository's MD-PIBT is Python. Evaluation and enumeration costs, and
  their ratio, will differ in an optimised C++ implementation. Time shares were measured under 4-way parallel load,
  and are indicative only.
* **One-shot MAPF, not lifelong.** The study used one seed (0) with the controlled tie-break, and 5 scenarios
  (points) or 3 (large) per map/density. Window = 3, `max_replans` = 100, EPIBT and parent strategy "10" only.
  Other windows or strategies ("0", "1" and the PIBT variant) were not measured.
* **Pooled numbers are dominated by a few congested configurations**, for example large maze at B=1 and large
  empty-64 at B=2. Medians and per-map values are reported and differ substantially from the pooled values.
* **REUSE-A** is an optimistic upper bound: it ignores the side effects of restoring a plan. **REUSE-B** is a sound
  lower bound on skippable *evaluations*, but it omits the memo's own time and memory costs and excludes enumeration.
  Neither is a runtime measurement.
* **The counterfactual unlock tests consider only the next attempt.** They do not simulate the cascade of replanning
  that clearing p would cause for other agents.
* **Chain-cost comparisons are observational and confounded.** M2clear-first chains occur in more congested
  situations, so their extra failures cannot be attributed to the selection rule. The "excess failures" numbers
  describe an association, not an effect.
* **Large-agent statistics rest on 24 configurations.** Several CIs are wide (for example M2path at B=2 is
  [6.6, 95.1]), and some groups contain as few as 35 chains.
* **Failed runs (time or step limits) are included.** Their counts reflect behaviour up to the limit, not to completion.
* Point-agent solutions were checked by the existing Stage 7 validator, and large-agent solutions by a new
  validator written for this stage. Neither validator is independent of the author of this study, but the new one
  was tested on corrupted solutions.

---

## 6. Conclusion on research motivation

* **Restoration of invalidated plans (the original thesis idea): not motivated.**
  * Zero opportunity at B=1.
  * At most 1.7% (points) or 2.9% (large) of evaluations at B≥2.
  * Consistent with the Stage 7 null result.
* **Conflict-directed parent selection: not sufficiently motivated as a primary research direction.**
  * Zero opportunity at B=1.
  * At B≥2, the existing rule nearly always picks a parent that really conflicts (M1 ≤2.8%).
  * The remaining inefficiency is mostly *backjump depth* (an ancestor must be cleared). This matches classical
    conflict-directed backjumping, which Stage 8 already identified as close prior work, so a conflict-directed
    selection rule would probably land in novelty category C.
  * Non-ancestor mis-selection affects ≤3.6% of all failures.
* **The most substantial measured inefficiency is repeated re-evaluation of candidates whose rejection reason has
  not changed (REUSE-B).** It is 15% (B=1) to 31% (B≥2) of evaluations, pooled, for point agents, and it is present
  at the default setting. It does not yet motivate a *research* direction on its own:
  1. Recording why a value was rejected and skipping it while the reason holds is **nogood / conflict-set
     recording**. That is well established in CSP and SAT, so novelty is likely weak (category C, possibly B for a
     MAPF-specific formulation).
  2. The benefit is heavy-tailed. Medians are 3.4% at B=1 and about 10% at B≥2, and close to zero in warehouse
     and random-128.
  3. In this Python code most time is spent on enumeration, which the memo does not reduce, and the memo's own
     cost is unmeasured.

  A narrow follow-up would be legitimate. It would combine:
  * a rejection memo, possibly with a "backjump to the ancestor that unlocks" pre-check (§3.7 point 4);
  * a controlled C++ timing comparison;
  * a targeted literature check of nogood recording in prioritised / PIBT-family MAPF.

  The appropriate framing would be an **engineering study**, not a novel algorithmic contribution, unless that
  literature check finds a genuine gap.

**Answer: the measurements do not provide sufficient motivation for a new research direction centred on parent
selection or plan restoration.** They identify one inefficiency, redundant rejection re-evaluation, that is large
enough to measure. It still needs (a) runtime evidence in an optimised implementation and (b) a prior-art check
before it could justify a research claim.

---

## 7. Reproducing

```
cd research
bash scripts/stage9_all.sh                  # plain + waste + parent, small and large (≈1,332 runs; hours on 4 CPUs)
python3 tools/analyze_stage9.py             # analysis_output.md + CSVs
python3 tools/analyze_stage9.py --figures   # figures
python3 tools/analyze_stage9.py --per-map   # waste_per_map.csv
python3 -m pytest tests -q                  # 59 tests
```

See `results/stage9/REPRODUCIBILITY.txt` for file SHA-256s at launch, the Python and NumPy versions, and
operational notes (the relaunch after the 2-hour background-task limit, and the tail runner).

Data layout:

* `results/stage9/{plain,waste,parent}/{small,large}/` holds `parts/` (per-run metrics jsonl, solution sha256,
  validator json), `events/` (gzip JSONL event streams for waste and parent), `logs/` and `upstream_rows.csv`.
* The solution `.npy` matrices themselves were deleted after validation and hashing, to save space.

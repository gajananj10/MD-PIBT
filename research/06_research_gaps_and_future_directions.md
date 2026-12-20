# Stage 8c: Research gaps and future directions

Basis: `04_literature_review.md` and `05_novelty_assessment.md` (verdict: core idea C, narrow residue B). Nothing in this document has been implemented or run. Every effect named below is a **hypothesis**.

Labels: [P] published claim, [R] repository fact, [I] my interpretation.

## 0. Gate before anything else: how much waste is there to remove?

All directions below that aim at efficiency depend on one unmeasured quantity: the volume of invalidated planned work at *realistic* bump bounds. So far it has only been measured at C=1 (zero) and C=1000 (large).
* [R] The existing instrumentation already counts invalidated planned agents, stashes, restorations and replan requests, so this needs **no algorithm change**.
* Run the original MD-PIBT only, over C ∈ {1, 2, 3, 4, 8, 16} and on `MDPIBT_bigagents`. The large-agent setting is where [5] reports MD-PIBT's main advantage.
* Record invalidated agents per window and their share of candidate evaluations. That share bounds what any subtree-preservation scheme can save.
* If waste is near zero at the settings where MD-PIBT is used, restoration should be kept only as an ablation in any future paper.

---

## Direction 1: Conflict-directed parent selection (the unimplemented half of the title)

* **Technical gap.**
  * [R] When an agent fails, MD-PIBT chooses which parent replans by a structural rule: last-added, random or first (`parent_selection_strat`, default `"10"`). This ignores *which* parent's path actually blocks the failing agent's candidates.
  * [P] CBJ [28] and dynamic backtracking [29] choose the backtrack target from the conflict set.
  * [I] In MD-PIBT with C>1 an agent can have several hard parents, so a wrong choice clears a subtree that did not cause the failure. That clearing is exactly the waste restoration later tries to undo.
  * A targeted search found no application of conflict-directed backjumping to MAPF/PIBT (absence from a limited search; see 04). PBS's conflict-driven *priority* search [16] is related but is not backjumping.
* **Expected benefit (hypothesis).** Fewer replan requests and fewer subtree clears per window. Possibly fewer forced waits, where the current rule asks a parent that cannot help.
  * This removes waste at the source, rather than undoing it afterwards as restoration does.
  * No effect is expected at C=1 (one parent).
* **Implementation difficulty: medium.**
  * Per failing agent, record which parent's reservations rejected each candidate path. This information exists inside `find_best_path`'s acceptance check (01 §1.1).
  * Then pick the parent that "explains" the most rejections, or the earliest such parent.
  * Risk: changing the backtrack target may break MD-PIBT's termination argument. Direction 2 is needed alongside.
* **Required experiments.**
  1. *Measurement only, no behaviour change.* Log, for every replan request in the original MD-PIBT, whether the selected parent is in the failing agent's conflict set. This gives the "mis-selection rate". If it is ~0, the direction is moot.
  2. Controlled variant on paired windows (the S2 harness): replan requests, clears, candidate evaluations and forced waits, compared with strategies 10/00/20.
  3. Sweep C ∈ {1, 2, 4, 8}, plus large agents.
  4. Serial runtime (S3-style).
  5. Liveness (0-failure check over ≥200 runs) and independent validation.

## Direction 2: Termination and liveness of MD-PIBT under plan-reuse extensions

* **Technical gap.**
  * [P] PIBT has a reachability guarantee on biconnected graphs [1, 2]. WinC-MAPF gives completeness for windowed planning [13].
  * [R] Upstream MD-PIBT has a failure branch for an agent with no parent: our copy records diagnostics there, mirroring upstream's `pdb.set_trace()`. A window can therefore reach a state the algorithm does not handle.
  * We observed that a natural reuse extension (v1 cascade) reaches that state in 21/100 stress runs, and that rootedness (R5/I3) prevents it in 0/200. **There is no proof.**
  * Whether [5] states a termination or liveness result for MD-PIBT could not be verified (no arXiv full-text access).
* **Expected benefit.**
  * A theorem stating sufficient conditions under which any reuse mechanism (restoration, inheritance, conflict-directed parent choice) preserves MD-PIBT's per-window termination. I3 (well-founded support, the TMS analogy in 04 §4) is a candidate invariant.
  * This would turn the narrow B residue into a defensible contribution, and would also protect Directions 1 and 3.
* **Implementation difficulty: medium–high.** Mostly theory. The upstream algorithm's own per-window guarantees must be established first, possibly with the authors' paper text.
* **Required experiments.**
  1. Exhaustive or randomised search over very small instances (a few agents, small grids, C ∈ {2, 3}) for parentless-failure states. Run it on original MD-PIBT, v1 cascade and rooted restoration, and record minimal counterexamples.
  2. Property-based tests asserting I3 at every step (the checker already exists in `selective_mdpibt.py`).
  3. Cross-check any proof against the 21 recorded v1 failures (`s1_b*_v1cascade/`).

## Direction 3: Cross-window reuse for multi-dependency planning (lifelong)

* **Technical gap.**
  * [P] EPIBT inherits the previous step's operations [4]. PUSH keeps existing paths as fallbacks with staggered subset replanning [14]. RHCR replans every h steps [9].
  * [R] In MD-PIBT, safe paths serve as the fallback.
  * [I] No work was found on reusing *multi-dependency* windowed plans across windows with the dependency structure preserved, e.g. carrying over the dependency graph or the previous window's dependants. Restoration across windows could act far more often than within a window, where it was confined to backtracks.
* **Risk of overlap.** PUSH (2026, same research group as MD-PIBT) is close. A literature re-check is required before starting.
* **Expected benefit (hypothesis).** Lower per-window planning cost in lifelong runs at 1k–10k agents.
* **Implementation difficulty: high.** The work must be in the C++ lifelong code (`lifelong/`, build at `/home/user/build-lifelong`). Throughput and timing must be measured in C++ because the Python cost model is not representative (the cache result).
* **Required experiments.**
  * Lifelong throughput and per-window runtime against MD-PIBT, EPIBT (with inheritance) and, if code is available, PUSH, on LoRR-style maps.
  * Agent counts of 1k–10k; pebble and rotation models; several seeds.
  * A validated collision-free check on every run.

## Direction 4: When does multi-dependency matter? Characterising and adapting C

* **Technical gap.**
  * [P] MD-PIBT's gains are reported mainly for large agents [5].
  * [R] Our study used only C=1 and C=1000. The batch runner offers no intermediate values.
  * There is no evidence on how waste, success and runtime change with C, or whether C should adapt (per agent or per window).
* **Expected benefit.**
  * Practical guidance for MD-PIBT users.
  * Supplies the decision gate in §0.
  * An adaptive-C rule may be a small but useful contribution.
* **Implementation difficulty: low** for the characterisation (parameter sweep, no code change). Medium for an adaptive rule.
* **Required experiments.**
  * Sweep C on homogeneous and large-agent instances.
  * Report success, flowtime, runtime, invalidated agents, replan requests and forced waits.
  * Use paired configurations and the same statistics as Stage 7.

## Direction 5 (prerequisite rather than research): C++ evaluation of restoration
* Our ~3% search-work reduction was measured in Python, where bookkeeping is expensive.
* Before restoration is dropped or claimed, port R0–R5 into the C++ code and measure on large agents. This needs no new idea, only engineering.
* It decides whether the ×0.931 effect in acting windows matters anywhere.

---

## Recommendation

**Change direction; keep selective restoration only as a supporting component or ablation.** Do not continue refining it as the main contribution.

* **Why.**
  * Its principle is already substantially addressed (PBS, dynamic backtracking, solution reuse; verdict C).
  * Its measured effect is small: −2.8% candidate evaluations causally, no runtime change, no effect at C=1.
* **Most promising contribution to investigate next:** Direction 1 (conflict-directed parent selection), paired with Direction 2 (a termination/liveness argument covering both Direction 1 and restoration).
  * Direction 1 addresses the cause of subtree invalidation and matches the project's original "conflict-explanation-guided" aim.
  * Direction 2 is where our R5/I3 finding can become a real result.
* **Order of work.**
  1. Run the §0 / Direction 4 measurement and Direction 1's mis-selection-rate measurement. Both are instrumentation-only, with no algorithm change.
  2. If either shows little addressable waste at realistic C and with large agents, reconsider the whole line of work before investing in theory or C++.

No journal-paper drafting has begun, as instructed.

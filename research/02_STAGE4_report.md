# Stage 4 report: instrumentation, formal conditions, selective implementation, tests

All upstream files are unchanged. `src/mdpibt_loader.py` checks the SHA-256 of `oneshot/MD-PIBT/MDPIBT.py`
(`b6087b1c…`, identical to commit 650da4d) before every run.

## 4.1 Instrumented original

* `src/instrumentation.py` wraps functions of a *private, freshly loaded* module instance in memory. The wrappers
  only observe; they do not change arguments or return values, and they consume no random numbers.
* Counters (definitions are in the module docstring):
  * replan requests and fallbacks;
  * invalidated agents, and of those, the ones that had a planned path;
  * candidate-list builds and rebuilds, and candidate paths generated;
  * candidate evaluations and bump checks;
  * cleanup operations and soft-to-hard conversions;
  * forced waits;
  * timers per function.
* `src/run_experiment.py` calls the upstream `main()` unchanged, so parsing, seeding, the simulation loop, the CSV row and
  the `.npy` output are all the upstream's own.
* The only behavioural substitution is `pdb.set_trace()`, which would block a batch run. It now raises an error that
  is recorded in the results.

### Verification: full agent paths (`results/verify_instrumented/`)

| Check | Result |
|---|---|
| Instrumented vs stored unmodified-baseline `.npy`, element-wise `np.array_equal` | **16/16 identical** (`path_equality.json`) |
| 17th baseline run (repeat of `random-32-32-20 s1 n150`): unmodified script re-run vs baseline vs instrumented | **identical** (byte-level array equality) |
| Upstream CSV rows, all non-runtime columns | **16/16 equal** |

### Measured upstream counters (`counters_table.csv`, `results/probe_bump/metrics.jsonl`)

| Setting | Invalidated agents that had a plan | Rebuild share of list builds | Enumeration share of window time |
|---|---|---|---|
| README default, `max_bump_agents = 1` (16 configs) | **0 in every run** | 0.1–5.1 % | 50–69 % |
| `max_bump_agents = 1000` (8 configs) | 0–613 per run | 0.2–14 % | ≈ 50 % |

With `B = 1`, every agent has at most one hard child. Every clear therefore invalidates only the failing agent, which
had no plan yet. Selective restoration has nothing to act on in the upstream default configuration. **All further
experiments use the multi-dependency setting `B > 1`.**

## 4.2 Formal preservation conditions

See `01_formal_preservation_conditions.md`. Summary:

* Validity of a window rests on three invariants:
  * I0: safe paths are pairwise consistent;
  * I1: planned paths are pairwise consistent;
  * I2: every planned-path vs unplanned-safe-path conflict is covered by a hard edge and a queued agent.
* A stashed plan `π̂_d` is restored only if all of the following hold:
  * R0: `d` is unplanned and was not forced onto its safe path;
  * R1: no vertex or swap conflict with **every** path in the current reservation table. This includes the new parent
    path, every other hard parent and every converted soft parent;
  * R2: the upstream search constraints are respected;
  * R3: the upstream bump bound is respected;
  * R4 (cascade): every stash-time hard parent of `d` is planned again.
* Restoration runs the upstream acceptance code. Otherwise `d` stays exactly as the upstream clear left it.
* Theorem: R0 and R1 preserve I0–I2, so validity is preserved. R2–R4 are fidelity conditions.

## 4.3 Implementation (`src/selective_mdpibt.py`)

A copy of the upstream `winPIBTPro` with three hooks:

* H1: a candidate-list cache;
* H2: stash before the *unchanged* upstream `clear_subtree`;
* H3: a restoration pass in acceptance order after the replanned parent succeeds.

Acceptance code is shared by normal planning and restoration. An optional runtime checker (tests only) asserts I1,
I2, reservation-table = table(agent_paths) and queue sanity before every queue iteration.

### Copy-equivalence verification (final code, `results/verify_selective_copy/`, `logs/stage4_verify_and_pilot.log`)

| Comparison | B = 1 (16 configs) | B = 1000 (8 configs) |
|---|---|---|
| `selective --restore none` vs upstream (global tie-break) | 16/16 identical paths | 8/8 identical paths |
| `--cache` only vs upstream, both with controlled tie-break | 16/16 identical paths | 8/8 identical paths |

The second row shows that the candidate cache is behaviour-preserving under controlled tie-breaking, as §4 of the
formal document predicts.

## 4.4 Tests (`tests/`, `logs/pytest_stage4.log`: 45 passed)

* `test_restoration.py` (17 tests) tests the predicate directly:
  * vertex conflict, swap conflict, swap at `t = 1` via the layout, and the legal following case;
  * multiple parents, where compatibility with one parent only is rejected and compatibility with all is accepted;
  * cascade R4, descendants of a non-restored agent, R0 stale and forced entries, R2 protected safe path, and the R3
    bump bound;
  * that safe paths of planned agents are not counted as bumps, and that the predicate does not mutate the tables;
  * randomized equivalence of the O(w) conflict lookup with the upstream `check_path_collision` and with a
    first-principles definition (3000 instances);
  * randomized equivalence of the R2 membership test with the upstream `temp_reservations` construction (EPIBT and PIBT);
  * the hard-descendant traversal on multiple branches and diamonds;
  * the upstream conservative clear: whole-subtree invalidation, soft→hard promotion, multi-parent requeue.
* `test_integration.py` (28 tests) runs full simulations of 5 policy/cache variants × 5 instances:
  * the instances are dense `empty-8-8`, `random-32-32-20`, `maze-32-32-2`, with B ∈ {3, 1000} and EPIBT and PIBT modes;
  * the runtime invariant checker is on, and every solution goes through the independent validator;
  * a tiny replan budget forces many safe-path fallbacks;
  * restorations and R1/R4 rejections are confirmed to occur, and stash bookkeeping is exact;
  * the in-process `restore none` run equals the upstream.
* The invariant checker also passes on the upstream logic (`restore none`), which is empirical support for the I0–I2 model.
* Not covered at integration level: R0, R2 and R3 rejections did not occur in the integration instances; they are
  covered by the predicate unit tests only.

## 4.5 Controlled pilot (single seed; NOT the comparison study)

`results/pilot_controlled_b1000_seed0/`: 8 configurations, B = 1000, seed 0, controlled tie-break, 4 runs in parallel.
136 of 136 completed solutions in the Stage 4 runs are valid.

| Variant | Completed | Success | Replan requests | Invalidated planned | Preserved | Candidate evals (paired geo-mean ratio vs upstream) |
|---|---|---|---|---|---|---|
| upstream (`origC`) | 8/8 | 4 | 3737 | 593 | – | 1.000 |
| cache only | 8/8 | 4 | 3737 | 593 | 0 | 1.000 (identical paths) |
| cascade | 8/8 | 5 | 2885 | 570 | 468 of 570 stashed | 0.927 |
| cascade + cache | 8/8 | 5 | 2885 | 570 | 468 | 0.927 (same paths as cascade) |
| independent (ablation) | **6/8: 2 crashes** | 4 of 6 | – | – | – | – |

Findings, without any improvement claim:

1. **Restoration occurs.** Under cascade, 82% of stashed plans were restored.
2. **The trajectories diverge from the upstream**, so outcome metrics are different experiments, not the same
   decisions made more cheaply. This pilot has one seed and 8 instances; no conclusion is drawn about quality.
3. **Wall-clock runtime under 4-way parallel execution is not usable for comparison.** The cache-only variant produces
   *identical* paths with 6% fewer list builds, yet measured 10% more window time. The comparison study must time
   runs serially, with repetitions, and report the variance.
4. **The `independent` policy (no R4) reached the upstream "failing agent without a parent" state** (`pdb.set_trace`)
   in 2 of 8 runs. The solutions it did produce were valid, as §3 predicts, but liveness broke. This is evidence that R4
   matters beyond priority fidelity. The `cascade` policy never reached that state in any run so far. That is not a
   proof that it cannot.

## 4.6 Limitations / open items

* Single seed in the pilot. Runtime measurements are confounded by parallel load.
* Restoration is attempted once per stash event. Entries rejected at the trigger are not retried later, which is a
  conservative design choice.
* The upstream liveness assumption (every failing agent has a parent) is not proven for the cascade policy.

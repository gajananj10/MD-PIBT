# Stage 7 — Controlled comparison study

Upstream `oneshot/MD-PIBT/MDPIBT.py` is unchanged: SHA-256 `b6087b1c…`, checked before every run.
All numbers below come from `results/study/analysis/analysis_output.md` and the CSVs next to it, which are
produced by `tools/analyze_study.py`.

## 1. Design

| Item | Value |
|---|---|
| Variants | **orig**: upstream, instrumented in memory.<br>**cache**: candidate-list cache only.<br>**restore**: rooted restoration, R0–R5.<br>**combo**: rooted restoration + cache.<br>Archived: **restore_v1** / **combo_v1**, cascade policy R0–R4 (see §3). |
| Tie-breaking | *Controlled* tie-break for every variant, `Random("seed|window|start|goal")`. |
| Settings, analysed separately | **Standard**: `max_bump_agents=1` (upstream README default).<br>**Multi-dependency stress**: `max_bump_agents=1000`. |
| Fixed parameters | window 3, commit 1, max_replans 100, EPIBT path strategy, parent strategy "10", step cap 2x. |
| Instances | random-32-32-20 with N ∈ {100,150,200,250}; warehouse-10-20-10-2-1 with N ∈ {100,150,200}; room-64-64-8 with N ∈ {100,200,300} |
| S1: outcomes | 10 densities × scenarios 1–5 × seeds {0,1} = 100 configurations per setting, × 4 variants (+2 archived). Instrumented, 4 runs in parallel. Deterministic counters. Every solution is validated independently and hashed. |
| S2: paired windows | At **every window, all 4 planners plan from the identical input state**: positions, priorities, safe paths, window index. Only the driver's plan is committed. Drivers: orig, and (stress setting) restore. 10 densities × scenarios 1–3 × seed 0 = 30 runs per driver. Removes trajectory divergence from the comparison. |
| S3: runtime | **Serial**, uninstrumented, 3 repetitions, variant order rotated per repetition. 10 configurations (scenario 1, seed 0) per setting. 240 runs. |
| Reproducibility | `results/study/REPRODUCIBILITY.txt`: commit `a7c7b08`, package versions, CPU (4-core Xeon 2.3 GHz), config. Scripts: `scripts/study_*.sh`, `scripts/study_rerun_rooted.sh`. |

## 2. Safety and liveness

| Setting | Variant | Runs | Completed | Liveness failures | Independently valid | Invalid |
|---|---|---|---|---|---|---|
| standard | orig / cache / restore / combo | 100 each | 100 | 0 | 100 | 0 |
| stress | orig / cache | 100 each | 100 | 0 | 100 | 0 |
| stress | **restore / combo (rooted)** | 100 each | 100 | **0** | 100 | 0 |
| stress | restore_v1 / combo_v1 (cascade, archived) | 100 each | 79 | **21** | 79 | 0 |

* **S2.** 90 driver runs on the rooted variant set: 0 liveness errors and 0 invalid solutions. Across 18,814 windows,
  0 non-driver planner calls raised an error.
* **S3.** 240/240 runs completed. **240/240 solutions are byte-identical** to the corresponding S1 solution, so
  instrumentation and parallel load do not change behaviour. Repetitions never produced differing solutions.
* Safety (no vertex or swap conflict, legal moves, correct starts) held in **every** solution produced in this study,
  including the 79 completed v1 runs. This agrees with the theorem (R0–R1 ⇒ I0–I2).
* **Liveness is not proven for the rooted policy.** It is observed: 0 failures in 200 rooted runs in the stress setting.

## 3. The v1 liveness failure and the R5 revision (finding)

* The pre-registered default policy (cascade, R0–R4) failed liveness in **21/100** stress runs, against 0 for the
  original.
* Diagnosis (formal doc §6):
  * In every reproduced crash, the agent that failed with no parent had earlier been restored **without a hard parent**.
  * All such restorations were restorations of agents **not in the queue**, i.e. agents the upstream leaves unplanned.
  * This violates rootedness (I3). The I3 assertion holds for upstream logic at every step of the integration tests.
* Fix: R5 restores only queued agents.
* The study was re-run for the rooted variants. The v1 data are archived unmodified in `s1_b*_v1cascade/` and
  `s2_b*_v1cascade/`.
* This is a design change made *after* observing the data. The rooted results below come from a fresh run, not a
  re-analysis.

## 4. Standard setting (`max_bump_agents=1`)

* **Restoration never acts:** 0 invalidated planned agents and 0 stashed in 100 runs. restore and combo produce
  **identical solutions to orig in 100/100 configurations**. So do cache and both v1 variants.
* Success 57/100 for every variant, by construction.
* **cache** reduces candidate-list builds by **4.6%** (3,865,957 → 3,687,200; every rebuild is served from the cache).
  Candidate evaluations are unchanged.
* **Runtime (S3, serial).** Geometric-mean wall-time ratio vs orig, 95% bootstrap CI over 10 configurations:

| Variant | Ratio | 95% CI | Configs faster | Wilcoxon p |
|---|---|---|---|---|
| cache | **1.169** | [1.143, 1.203] | 0/10 | 0.002 |
| restore | **1.015** | [1.002, 1.028] | 3/10 | 0.065 |
| combo | **1.162** | [1.144, 1.181] | 0/10 | 0.002 |

  Since restore never acts here, its ~1.5% is the overhead of the research copy plus bookkeeping (sequence numbers,
  closures).

**Conclusion for the standard setting.** The selective method is behaviourally inert. It cannot improve anything,
and it costs about 1.5% runtime, while the cache costs about 17%. Nothing measured in the stress setting transfers to
this setting.

## 5. Multi-dependency stress setting (`max_bump_agents=1000`)

### 5.1 End-to-end outcomes (S1; trajectories diverge)

* Restoration acts: 48,359 stashed, **24,910 restored (51.5%)**. Rejections:

| Rejection | Count |
|---|---|
| R5 not queued | 15,794 |
| R1 reservation conflict | 5,391 |
| R4 parent not planned | 2,263 |
| R2 protected safe path | 1 |
| R3 bump bound | 0 |

* restore produced the same solution as orig in only 23/100 configurations, so outcome and effort comparisons are
  comparisons between **different trajectories**:

| vs orig (paired by configuration) | restore |
|---|---|
| Success | 51 vs 48. Only-restore 5, only-orig 2; exact McNemar **p = 0.45** |
| Flowtime | geometric-mean ratio 0.998 [0.992, 1.005]; 39 better / 36 worse; Wilcoxon **p = 0.79** |
| Makespan | 0.990 [0.977, 1.003]; 20 better / 7 worse; Wilcoxon **p = 0.053** |
| Replan requests (sum) | 142,088 vs 159,853 (−11%) — confounded by divergence |
| Candidate evaluations (sum) | 23.35 M vs 25.60 M (−8.8%) — confounded by divergence |

**No outcome difference is statistically supported.** The end-to-end effort reductions are **not** attributed to
restoration on this evidence. §5.2 isolates the causal per-window effect.

### 5.2 Causal per-window effect (S2, identical inputs)

Ratio of per-run summed effort vs orig on the same window inputs. Geometric mean over 30 runs, 95% bootstrap CI.

| Driver | Variant | Candidate evals | List builds | find_best_path calls | Window time\* | Windows whose plan differs |
|---|---|---|---|---|---|---|
| orig | cache | 1.000 [1.000, 1.000] | 0.929 [0.899, 0.956] | 1.000 | 1.171 [1.150, 1.191] | 0 / 6,290 |
| orig | restore | **0.972 [0.957, 0.988]** | 0.994 [0.990, 0.998] | 0.993 | 1.002 [0.996, 1.009] | 430 / 6,290 |
| orig | combo | 0.972 [0.956, 0.988] | 0.929 [0.900, 0.957] | 0.993 | 1.167 [1.144, 1.189] | 430 / 6,290 |
| restore | restore | 0.982 [0.959, 1.006] | 0.996 [0.992, 0.999] | 0.995 | 1.009 [1.003, 1.016] | 458 / 6,308 |

\*Window time is in-process time while S2 ran 4 processes in parallel, so it is indicative only. S3 is the runtime
measurement.

* **Harness check.** cache differs from orig in 0 of 12,598 windows, as designed.
* **Windows where restoration acted** (677 of 6,290 with the orig driver): candidate evaluations ×0.931, list builds
  ×0.972, window time ×0.974.
* **All other windows:** effort ×1.000, time ×1.008, which is the bookkeeping overhead.
* **Plan quality on identical inputs:**
  * The goal-distance sum at window end is +0.002% for restore (orig driver: 6 runs better, 14 worse; sign test
    p = 0.115; Wilcoxon p = 0.054).
  * Forced waits: 55 vs 74 (−19) with the orig driver and −20 with the restore driver. Not significant: sign test
    p = 0.29 and 0.23 (`s2_quality_tests.md`).
* **Interpretation.** On identical inputs, rooted restoration causes a small reduction in search work: about 2–3%
  fewer candidate evaluations overall, about 7% in the windows where it acts. The CI for the restore-driven run
  includes 1. There is no measurable change in window time. Plan quality and forced-wait differences are not
  statistically distinguishable from zero.

### 5.3 Runtime (S3, serial, uninstrumented)

| Variant | Ratio vs orig | 95% CI | Configs faster | Wilcoxon p | Same solution as orig |
|---|---|---|---|---|---|
| cache | **1.123** | [1.092, 1.149] | 0/10 | 0.002 | 10/10 |
| restore | **1.022** | [0.992, 1.061] | 3/10 | 0.56 | 2/10 |
| combo | **1.147** | [1.095, 1.199] | 1/10 | 0.004 | 2/10 |

* Repetition spread (max−min)/median: median 3.6%, maximum 23.1%.
* **Restoration has no detectable runtime effect. The cache is significantly slower.**

## 6. Why the cache is slower despite identical decisions and fewer builds

* Serial probe (`tools/gc_probe.py`, output in `analysis/gc_probe_random-32-32-20_s1_n200_b1000.jsonl`; one configuration, single runs, so this is
  mechanism evidence, not a measurement):

| Variant | GC | Simulate time (s) | GC collections | GC time (s) |
|---|---|---|---|---|
| orig | on | 3.79 | 71 | 0.01 |
| research copy, no hooks | on | 3.84 | 71 | 0.01 |
| cache | on | 4.10 | **1,479** | **0.31** |
| cache | off | 3.88 | 0 | 0 |

* Retaining every candidate list for the whole window keeps the net allocation count high. That triggers about 20×
  more CPython cyclic-GC collections, which account for essentially the whole slowdown.
* With GC disabled, the cache is not faster either: the avoided builds are a small share of the work.
* This is a property of **this Python implementation**. It says nothing about a C++ implementation such as
  `lifelong/`, where the trade-off would have to be measured separately.

## 7. Answers to the study questions

| Question | Answer (evidence) |
|---|---|
| Success | Standard: identical. Stress: 51 vs 48, not significant (p = 0.45). |
| Safety validation | 100% valid in every variant and setting (≈1,640 validated solutions in this study). |
| Liveness failures | Original 0; cache 0; rooted restoration 0/200 stress runs (observed, not proven); v1 cascade 42/200 (21 restore + 21 combo). |
| Candidate evaluations | Causal, on identical inputs: −2.8% [−4.3%, −1.2%] with the orig driver; CI includes 0 with the restore driver. |
| List builds | cache −4.6% (standard), −7% (stress). Restoration −0.6% causal. |
| Invalidations / restorations | Standard: 0 invalidated plans, so nothing to restore. Stress: 51.5% of stashed plans restored. |
| Replanning requests | −11% end-to-end in stress, but confounded by divergence; not claimed as causal. |
| Runtime | Restoration: no detectable effect (1.02, CI [0.99, 1.06]). Cache: +12–17%, significant. |

**No performance improvement is claimed.** In this Python implementation, the evidence supports a small, real reduction
in search work from restoration in the multi-dependency setting. That reduction is not large enough to show up in
runtime, and restoration is behaviourally inert in the default setting.

## 8. Limitations

* 3 maps and 10 densities; window 3; a single parameterisation of the other knobs. The stress setting uses an extreme
  `max_bump_agents=1000` (the batch runner's other value). Intermediate values were not studied.
* S3 uses 10 configurations per setting and 3 repetitions. Shared cloud CPU; the maximum repetition spread was 23%.
* Sixteen S3 samples overlapped with ~10 s of my analysis process. They were discarded
  (`s3_timing/overlap_discarded/`, list in `rerun_overlap_list.txt`) and re-run serially.
* S2 window times were measured under parallel load.
* The rooted policy was introduced after observing S1 data (§3). Its evaluation is a fresh run, but the policy choice
  is data-informed.
* The large-agent variant (`MDPIBT_bigagents`), the PIBT path strategy and the lifelong C++ code were not studied.

# Stage 3 — Task 6: Final gap assessment

**Candidate direction:** uncertainty-aware decentralized coordination of
mutually reactive agents on discrete grids. Can individually calibrated
predictions be turned into system-level safety assurances?

## Labels

| Label | Meaning |
|---|---|
| [FT] / [ABS] / [META] | Literature evidence (see `literature_verification.md`). |
| [DED] | Our own deduction (`system_level_safety_analysis.md`). |
| [INT] | Our own interpretation or judgement. |

## Verdict

**"Narrow gap remains, but novelty is uncertain."**

The other three verdicts were rejected for these reasons:
- **Not "Gap not supported."** No verified paper delivers the specific
  combination described in Q2.
- **Not "Gap substantially addressed."** The closest works each lack at
  least two of the defining elements (table under Q1).
- **Not "Strong candidate gap."**
  1. The core idea — mutual, distributed CP with endogenous shift — has
     very recent and strong prior work (MA-ICP, Nov 2026). Its follow-ups
     could close the remainder.
  2. Forward-citation search was impossible.
  3. HiRiSC's full text is unread.
  4. Our own analysis suggests the clean version of the question has
     either a vacuous or a trivial answer, unless progress is built in.

## Q1. Has this already been addressed?

**Partially, by several separate lines. None covers the whole
combination.**

| Element | Covered by | Missing in that work |
|---|---|---|
| Agents predict each other; predictions change behaviour | MA-ICP [FT], Binny [FT], Mirzaeedodangeh [FT], Huang [FT], Wang [FT] | Grids, simultaneous discrete conflicts, all-agent horizon guarantee, progress |
| Decentralized decisions | MA-ICP [FT], Huriot [FT, TA only], PIBT [FT, deterministic] | — |
| Discrete grid with a joint statistical safety guarantee | CP-Solver [FT] | Reactive agents (independence assumed), decentralization |
| N-agent stability threshold for mutual prediction | Reflexivity Threshold [FT], Piliouras & Yu [FT] | Collisions, coverage, discrete actions |
| Decision-dependent shift with a safety guarantee | Online Conformal Shielding [FT] | Multi-agent; only an average guarantee |
| Decentralized grid MAPF under packet loss | HiRiSC [ABS] | Formal guarantees (unknown); calibrated uncertainty (not indicated) |

## Q2. What exact aspect remains?

The aspect that remains [INT, bounded by the search limits]:

> A **sufficient condition**, and an analysis, under which N
> decentralized, mutually reactive agents moving **simultaneously on a
> grid**, each using calibrated predictions of its neighbours, achieve a
> **horizon-wide joint** collision-freedom guarantee **together with a
> progress (deadlock/livelock-freedom or reachability) guarantee**.

It must also characterize when the calibration–reaction loop is stable.
That is a discrete analogue of ρ(Γ) < 1.

Two sub-aspects also remain:
- (a) the **frozen-fixed-point** phenomenon, where coverage and safety
  hold but progress does not, formalized and avoided;
- (b) whether PIBT's priority structure can provide the progress part
  while predictions replace part of the communication.

## Q3. A genuine research problem, or application/benchmark adaptation?

**It depends on whether a theorem is achieved [INT].**
- **With a theorem** of the kind in Q5, it is a genuine (if narrow)
  research problem. It sits at the meeting point of interactive CP,
  performative stability and MAPF.
- **Without a theorem** — for example, plugging MA-ICP or CP-Solver-style
  calibration into PIBT on POGEMA and reporting collision rates — it is an
  **application/benchmark adaptation**. That would be weak against
  CP-Solver, MA-ICP and HiRiSC.

## Q4. Journal-worthy?

**Conditionally [INT].**
- A result combining a joint safety guarantee with a progress guarantee
  for decentralized reactive agents on grids, validated at scale, would
  suit venues where CP-Solver/Lindemann-group work appears:
  - robotics/control letters;
  - T-RO-type journals;
  - AIJ/JAIR for the MAPF angle.
- An empirical-only adaptation would at best be a workshop or conference
  short paper, given the competitors.

The user's PhD time budget is not known to us, so feasibility within it is
[NV].

## Q5. What theoretical result would make it meaningful?

These are candidate *types* of result. We do not propose an algorithm.

1. **A composition theorem.** Explicit conditions under which per-agent
   calibrated neighbour predictions give
   P(no collision ∀t ≤ T, ∀i,j) ≥ 1−δ:
   - the locality radius;
   - the score dependence structure, or a bound on dependence;
   - a planner feasibility rule;
   - an edge-level prediction.

   The bound should beat the naive union bound in N·T (§2.1 of the safety
   analysis). Otherwise it is trivial.
2. **A stability condition for the calibration–reaction loop on discrete
   actions.** It must cover existence, uniqueness and convergence of the
   fixed point under recalibration, analogous to L_MPC·L_CP < 1 (Binny) or
   ρ(Γ) < 1 (Reflexivity Threshold). It must also come with a
   **counterexample** showing that instability occurs when the condition
   is violated.
3. **A safety-with-progress result.** For example, reachability in the
   sense of PIBT Theorem 2, preserved with high probability when predictions
   replace messages. Or an impossibility result: no calibrated
   decentralized policy class can have both properties without
   communication of a certain size.

   An impossibility result would also be a meaningful contribution [INT].

## Q6. What experimental evidence is needed?

**Metrics** (§4 of the safety analysis):
- empirical **joint, horizon-wide** collision-free rates, not per-prediction
  coverage;
- deadlock/livelock rates;
- throughput, against N and density.

**Comparisons**
- **Deterministic baselines**: PIBT with reliable communication, and
  Causal-PIBT.
- **Statistical baselines**: a CP-Solver-style centralized baseline, an
  MA-ICP-style baseline, and a naive marginal-CP baseline. The naive
  baseline shows the gap between coverage and safety.
- **Communication baselines**: lossy-communication baselines
  (HiRiSC-like, where reproducible).

**Stress tests**
- correlated-error and reactive-agent stress tests (shared predictor,
  congestion);
- an instability probe: a recalibration loop at increasing density.

Independent collision validation must be separate from the planner, per
the standing rules.

None of this has been run. The Stage 3 boundary is "no experiments".

## Q7. Strongest competitors

1. **MA-ICP** (Cherenson & Panagou 2026) — distributed mutual CP.
2. **CP-Solver** (Strawn, …, Koenig, Lindemann 2025) — grid MAPF with a
   joint CP guarantee.
3. **Reflexivity Threshold** (Mahrous & Di Pietro 2026) — N-agent
   performative stability theory.
4. **Binny & Dixit 2025** and **Mirzaeedodangeh et al. (L4DC 2026)** —
   interactive CP.
5. **Online Conformal Shielding** (Choi et al. 2026) — decision-dependent
   safety shielding.
6. **HiRiSC** (MST 2026) — decentralized grid MAPF with PIBT-like
   arbitration under packet loss (abstract only).
7. **PIBT / Causal-PIBT** — deterministic decentralizable grid baselines
   that make prediction unnecessary when communication works.

## Q8. What evidence would make us abandon the direction?

Abandon or re-scope if **any** of the following is found:
1. A paper, likely among the forward citations of MA-ICP or CP-Solver, that
   gives a joint horizon-wide guarantee for decentralized reactive agents
   on grids.
2. HiRiSC's full text shows a formal safety guarantee under loss using
   calibrated or probabilistic prediction.
3. Our own analysis shows that every non-vacuous composition bound reduces
   to the union bound, *and* that the progress part follows trivially from
   PIBT. The contribution would then be incremental.
4. Preliminary checks show that in realistic grid densities, reliable
   two-hop communication is cheap enough that prediction offers no
   practical advantage over PIBT. The motivation would then fail.
5. The recalibration loop is shown to be generically unstable in dense
   grids, with no meaningful stability region. This would *also* be a
   publishable negative result, but a different paper.

## Recommended next steps (investigation only; no design)

1. Obtain HiRiSC's full text legitimately (library or author request).
2. Run a forward-citation search for MA-ICP, CP-Solver, Binny and PIBT
   from a machine with Semantic Scholar or Google Scholar access. This
   requires the user or a network change the user approves.
3. Read MA-ICP's guarantee section again, specifically for grid
   applicability and κ.
4. Only then decide whether to invest in the Q5 theory.

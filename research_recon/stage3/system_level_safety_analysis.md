# Stage 3 — Task 2: From individual coverage to system-level safety

## Status labels

| Label | Meaning |
|---|---|
| **[THM]** | A theorem or standard result stated in a cited paper or textbook. |
| **[PAPER]** | An assumption or statement verified in a paper's full text (see `literature_verification.md`). |
| **[DED]** | Our own deduction. The argument is given here. It has **not** been peer-reviewed, and the elementary steps should be checked before reuse. |
| **[CONJ]** | Our own conjecture or open question. Not established. |

## 0. Setting and notation

- Agents: i ∈ {1..N}.
- Time: discrete, t = 1..T.
- Graph: grid graph G = (V, E).
- Configuration: s_t = (s_t^1, …, s_t^N) ∈ V^N.
- Prediction set: agent i forms C_t^{ij} ⊆ V (or ⊆ E for moves). It is a
  prediction set for agent j's next location s_{t+1}^j, built from i's
  observations and a calibrated score threshold q̂^{ij}.
- Policies: every agent chooses its move simultaneously, using its
  prediction sets, through a policy π^i.
- Miscoverage events:
  - M_t^{ij} = { s_{t+1}^j ∉ C_t^{ij} } — a single miscoverage.
  - Vertex collision: s_{t+1}^i = s_{t+1}^j, i ≠ j.
  - Swap (edge) collision: s_{t+1}^i = s_t^j ∧ s_{t+1}^j = s_t^i.

## 1. Six guarantee types (formal)

The probability in A–C is over the calibration data and the test point,
under an explicit data-generating assumption — usually exchangeability.

**A. Marginal coverage**
- P( Y_{n+1} ∈ C(X_{n+1}) ) ≥ 1−α.
- Averaged over calibration draws *and* test points.
- **[THM]** Split conformal prediction under exchangeability: Vovk et al.;
  Angelopoulos & Bates tutorial.

**B. Conditional coverage**
- *Test-conditional:* P( Y ∈ C(X) | X = x ) ≥ 1−α for (almost) all x.
- *Calibration-conditional (PAC):* P_{cal}( P(Y∈C(X) | cal) ≥ 1−α ) ≥ 1−δ.
- **[THM]** Exact test-conditional coverage is impossible distribution-free
  for continuous X without trivial sets (Vovk 2012; Barber et al.,
  *Information and Inference* 2021) [cited from memory, **NV this
  stage**].
- Calibration-conditional (PAC) guarantees are achievable via
  Beta/binomial quantiles. MA-ICP uses this form per agent class [PAPER].

**C. Joint (simultaneous) coverage**
- Over K targets: P( ∀k: Y_k ∈ C_k ) ≥ 1−α.
- Examples: horizon steps, or several agents.
- **[THM]** Achievable by:
  - a union bound with α/K per target;
  - a max-type normalized score (Cleaveland AAAI 2024; Yu Automatica 2026
    over agents × times);
  - copulas (CopulaCPTS).
- All of these need the *whole vector* to be exchangeable with the
  calibration vectors [PAPER].

**D. Per-timestep safety**
- For each t: P( no collision at step t ) ≥ 1−δ.

**E. Horizon-wide (trajectory) safety**
- P( ∀t ≤ T, ∀i≠j: no collision ) ≥ 1−δ.
- This is the form of CP-Solver's one-shot guarantee [PAPER]. It assumes
  the uncontrolled agents are independent of the controlled ones.

**F. Time-averaged guarantee**
- limsup_T (1/T) Σ_t 1{event_t} ≤ α (+ O(1/T)).
- Deterministically, or with high probability, for arbitrary sequences.
- **[THM]**:
  - ACI Prop. 4.1: deterministic, any sequence;
  - CDT: average risk;
  - Online Conformal Shielding: high-probability average safety cost.

### 1.1 Why the six types are not interchangeable

| Implication | Holds? | Reason |
|---|---|---|
| A ⇒ B | ✗ | **[THM]** A marginal guarantee can be met by over-covering easy x and under-covering hard x. Dense, congested grid states are plausibly the "hard x" [DED]. |
| B ⇒ A | ✓ | Integrate over x [elementary]. |
| A per target ⇒ C | ✗ | Only C ≥ 1−Kα, by the union bound. **[THM]** (Bonferroni/Boole). |
| C ⇒ A per target | ✓ | Elementary. |
| D for all t ⇒ E | ✗ | Only E ≥ 1−Tδ by the union bound. With T = 500 steps and δ = 0.01, the bound is vacuous [DED, elementary]. |
| E ⇒ D | ✓ | Elementary. |
| F ⇒ D | ✗ | **[THM-consequence, DED]** ACI's bound allows *runs* of consecutive miscoverages, provided they are compensated later. A one-step miscoverage may be unrecoverable (a collision ends the run). Long-run frequency says nothing about the step at which the collision occurs. |
| D or E ⇒ F | ✓ in expectation | Only for the frequency of the *same* event. |
| Coverage (A–C, F) ⇒ collision-freedom (D–F) | ✗ in general | See §2.4. Coverage is about prediction sets. Safety additionally needs the *planner* to avoid the sets, and needs the sets to be valid *for the policy actually executed*. |

## 2. Does individual coverage imply system safety with N mutually reactive agents?

**Short answer: no, not without additional structure.** There are six
reasons, each labelled.

### 2.1 Multiple error events (multiplicity)

**[THM]** Union bound. With N agents, each holding N−1 pairwise
predictions over T steps, there are K = N(N−1)T miscoverage events. Then

  P( ∃ i,j,t: M_t^{ij} ) ≤ Σ P(M_t^{ij}),

which is ≤ Kα if each pairwise prediction has marginal level α.

**[DED]** Bounding a system failure by δ *without dependence assumptions*
requires α ≤ δ/K. For N = 100, T = 100 and δ = 0.05:
- α ≈ 5·10⁻⁸;
- split CP then needs at least about 1/α ≈ 2·10⁷ calibration points per
  predictor before the quantile is finite.

Locality reduces K. Only neighbours within two hops can collide on a grid
(the same locality PIBT uses), so K ≈ N·d·T with d ≤ 12 cells within
Manhattan distance 2 [DED]. K still grows linearly in N·T.

### 2.2 Correlated errors

**[DED]** Joint behaviour depends on the dependence structure. Take 95%
marginal coverage per agent.
- **Independent errors:** all N predictions are correct together with
  probability 0.95^N, which is ≈ 0.6% for N = 100.
- **Comonotone errors** (all fail together): joint coverage is 95%.
- The truth for mutually reactive agents is **unknown a priori**.
  - Shared scene features plausibly correlate errors: congestion, a
    common learned predictor, and the same priority rule.
  - Muthali et al. sidestep this by *assuming* the agents act independently
    given the past [PAPER].
  - CP-Solver assumes independence of the uncontrolled agents from the
    controlled agents [PAPER].
  - Joint methods (Cleaveland, Yu, CopulaCPTS) capture dependence only if
    the *joint* calibration trajectories are exchangeable with the test
    trajectory [PAPER].

### 2.3 Simultaneous decisions

**[DED]** Agent i plans against C^{ij} while j plans against C^{ji}. Both
sets were calibrated on data from *some* policy profile π_cal. At test
time both agents use new set-dependent policies.

- j's true move is drawn from π^j(· | C^{ji}). That depends on q̂^{ji},
  which depends on calibration data, which depends on π^i, which depends on
  q̂^{ij}, and so on.
- The calibration and test scores are then not exchangeable, unless the
  profile is a fixed point. This is the endogenous-shift problem (Binny;
  Mirzaeedodangeh; MA-ICP) [PAPER].
- Grid-specific failure: two agents may each correctly predict that the
  other *would* stay. Both then move into the same free cell or swap.
  Each prediction was right under the calibration policy and wrong under
  the joint test policy.
- Decentralized Master-Mind names the learning-side version of this:
  independently sampled, locally valid choices recombine into incompatible
  joint actions [ABS].

### 2.4 Feedback: coverage does not imply collision-freedom, and safety does not imply progress

**(a) Safety needs a planner condition. [DED]**

Assume C^{ij} covers s_{t+1}^j and i chooses s_{t+1}^i ∉ ∪_j C^{ij}. Then
no vertex collision occurs between i and j. This is the standard
"if constraints feasible then safe with 1−δ" pattern of Lindemann-type
conformal MPC [PAPER].

It needs two things:
- **feasibility** — some admissible move avoids all sets, with "wait"
  always available;
- an **edge-level** prediction, to exclude swaps.

Feasibility of "wait" is not enough either. A waiting agent can be hit by
another agent's miscovered move.

**(b) The frozen fixed point. [DED]**

The trivial policy "always wait if any neighbour's set intersects my
neighbourhood" produces a **self-confirming** equilibrium:
1. Everyone waits.
2. The observed data then show that others stay.
3. Recalibrated sets become small and correct.
4. Coverage holds and there are no collisions.
5. Nobody moves.

Coverage and safety can therefore both be satisfied *vacuously*. Any
meaningful guarantee must couple safety with **progress**.
- Binny reports baseline CP deadlock [PAPER].
- Huang reports infeasibility at high coverage [PAPER].
- Wang reports a "logical deadlock" [PAPER].
- CP-Solver reports lifelong deadlocks [PAPER].

All four are consistent with this deduction.

**(c) Instability. [PAPER + DED]**

- Binny: the 3-agent ICP fixed point is unstable.
- Performative-prediction theory:
  - convergence needs a contraction condition (ε < γ/β; ρ(Γ) < 1);
  - otherwise there is divergence (Perdomo), chaos (Piliouras & Yu), or
    linear regret (Reflexivity Threshold).

We expect, but have not shown [CONJ], that the effective reflexivity in
dense grid traffic is large: one agent's yield decision changes its
neighbours' options discretely.

### 2.5 Shifting distributions

**[THM]** Under arbitrary shift, the only distribution-free guarantee
available is time-averaged (type F): ACI, CDT, Online Conformal Shielding.

**[DED]** Type F does not give D or E (§1.1). Using ACI-style adaptation
for safety therefore guarantees a long-run collision *rate*, not a
collision-free run. This is Huriot & Sibai's actual guarantee type
(average risk) [PAPER].

Getting E under decision-dependent shift requires a structural
assumption:
- a fixed point/contraction (Binny);
- a Lipschitz response with robust CP (Mirzaeedodangeh);
- bounded score sensitivity κ (MA-ICP);
- or independence (Muthali, CP-Solver).

### 2.6 Accumulated risk over the horizon

**[DED]** Suppose a per-step conditional failure ≤ δ_t holds *given the
past*. Then P(failure by T) ≤ Σ δ_t, by a union bound / supermartingale
argument. Lifelong MAPF has unbounded T, so any fixed per-step δ gives
failure probability → 1 as T → ∞.

The meaningful long-horizon targets are therefore:
- (i) a collision *rate* (type F);
- (ii) a horizon-specific E with δ_t = δ/T;
- (iii) a hard guarantee — a deterministic shield fallback, as in
  PIBT-style deterministic collision freedom, with probabilistic
  statements kept only for *efficiency/progress*.

This choice is a design decision for any future work. It is not resolved
here.

## 3. What is established vs. open

| Question | Status |
|---|---|
| Union bound over N·T events (Boole) | Established [THM] |
| Joint CP over horizon/agents under exchangeable trajectories | Established [THM/PAPER]: Cleaveland, Yu, CopulaCPTS |
| Joint MAPF safety with non-reactive uncontrolled agents (centralized) | Established, preprint [PAPER]: CP-Solver |
| Coverage at an interactive fixed point (single ego / few agents) | Established under contraction [PAPER]: Binny, Mirzaeedodangeh |
| Distributed mutual CP with sensitivity bound | Established, preprint, continuous [PAPER]: MA-ICP |
| N-agent performative stability threshold | Established for strongly convex continuous losses, preprint [PAPER]: Reflexivity Threshold |
| Individual coverage ⇒ system collision-freedom for N mutually reactive agents on a grid with simultaneous moves | **Not established anywhere we found.** Our deductions (§2.1–2.4) say it is **false in general**. |
| A sufficient condition under which it holds *jointly with progress* | **Open** [CONJ]. This is the only part that might constitute a research contribution. |

## 4. Explicit warning

A 95% marginal coverage guarantee per prediction does **not** imply 95%
collision-free execution:
- for one agent pair over one step, because of planner feasibility and
  edge conflicts (§2.4a);
- for N agents, because of multiplicity (§2.1);
- over T steps, because of accumulation (§2.6);
- under mutual reaction, because exchangeability fails (§2.3).

Any experiment should report empirical joint, horizon-wide collision-free
rates. It should never report per-prediction coverage as a proxy for
safety.

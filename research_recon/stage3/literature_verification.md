# Stage 3 — Task 1: Literature verification

The candidate direction is uncertainty-aware decentralized coordination among
mutually reactive agents on a discrete grid. It is treated here as a
hypothesis to test, not as a novelty claim.

## Evidence labels

| Label | Meaning |
|---|---|
| **[FT]** | Full text read (arXiv PDF), key passages extracted. Line references point to our local text extraction (scratchpad, not committed). |
| **[ABS]** | Abstract only (Consensus record or arXiv listing). Nothing beyond the abstract is inferred. |
| **[META]** | Metadata only (Crossref and/or arXiv abstract page). |
| **[REPO]** | Source-code repository inspected. |
| **[NV]** | Not verified. |
| **[SEC]** | Secondary: stated in another paper's reference list, not checked at the source. |

Where a peer-reviewed version exists, we read the arXiv version. We did
**not** verify that the arXiv text equals the published version (doi.org
and publisher sites are outside the network allowlist).

## Column key for the tables

- **Reactive?** — are the *other* agents modelled as reacting to the
  controlled agent(s)?
- **Pred→beh?** — do the predictions/decisions influence the other agents'
  subsequent behaviour, i.e. is the distribution shift decision-dependent?
- **C/D** — centralized or decentralized decision making.
- **Guarantee type** — M = marginal; CC = calibration-conditional (PAC);
  J = joint over time and/or agents; TA = time-averaged; none = no
  guarantee.
- **Coll.** — is collision avoidance *guaranteed*, and under which
  condition?
- **Prog.** — is deadlock, progress or completeness addressed?

---

## Area 1 — Performative prediction (single learner)

### P1. Perdomo, Zrnic, Mendler-Dünner, Hardt — "Performative Prediction" [FT]

**Bibliographic data**
- arXiv 2002.06673 (v4, 26 Feb 2021).
- ICML 2020, PMLR 119 — venue [SEC], taken from Binny & Dixit's reference
  list.

**Problem.** Predictions change the distribution they predict: D(θ).

**Guarantee.** Repeated risk minimization converges to a performatively
stable point if three conditions hold:
- the loss is β-smooth and γ-strongly convex;
- D(·) is ε-sensitive (Wasserstein-1);
- ε < γ/β.

If the conditions fail, it can diverge.

**Remaining columns**
- Reactive: the population reacts to the deployed model, but there is no
  agent-level model.
- Pred→beh: **yes** — this is the defining feature.
- C/D: single learner.
- Coll. / Prog.: not applicable.

**Grid limitations.** Continuous parameter space with strong convexity.
Collision and deadlock events are 0/1 losses that are not convex [own
interpretation]. No safety-under-risk statement.

### P2. Fannjiang, Bates, Angelopoulos, Listgarten, Jordan — "Conformal Prediction Under Feedback Covariate Shift for Biomolecular Design" [FT]

**Bibliographic data**
- PNAS 119(43) e2204569119, 2022.
- DOI 10.1073/pnas.2204569119; arXiv 2202.03613.

**Problem.** The test input is chosen using a model trained on the
calibration data, so the test point depends on the training data.

**Guarantee.** Marginal coverage via weighted CP. This requires:
- only P_X shifts, while P_{Y|X} stays fixed;
- a likelihood ratio that is *known/computable*.

**Remaining columns**
- Reactive: no agents.
- Pred→beh: yes, on the input side only.
- C/D: single learner.
- Coll.: not applicable.

**Grid limitations.** In mutual prediction, the *conditional* behaviour
P(Y|X) of the other agents changes, because they react. That violates the
"P_{Y|X} fixed" assumption [own deduction from the paper's stated
assumption].

## Area 2 — Multi-agent performative prediction

### P3. Narang, Faulkner, Drusvyatskiy, Fazel, Ratliff — "Multiplayer Performative Prediction: Learning in Decision-Dependent Games" [FT]

**Bibliographic data**
- arXiv 2201.03398 v2.
- Venue [NV] in this stage. Crossref returned a related but different
  NeurIPS 2023 paper: "Online Performative Gradient Descent for Learning
  Nash Equilibria in Decision-Dependent Games", DOI 10.52202/075280-2077
  [META].

**Problem and guarantee.** Each player's data distribution depends on all
players' actions. The paper compares performatively stable equilibria with
Nash equilibria. Convergence results hold for strongly monotone games.

**Remaining columns**
- Reactive: **yes** (players are coupled).
- Pred→beh: **yes**.
- C/D: decentralized learners.
- Guarantee: convergence or regret only — no coverage, no safety.
- Coll. / Prog.: no.

**Grid limitations.** Continuous strategies and strong monotonicity; there
is no discrete action/collision structure.

### P4. Piliouras & Yu — "Multi-agent Performative Prediction: From Global Stability and Optimality to Chaos" [FT]

**Bibliographic data**
- arXiv 2201.10483.
- EC 2023, DOI 10.1145/3580507.3597759 [META].

**Finding.** Learning dynamics:
- converge for a small number of agents and small learning rates;
- show **phase transitions to chaos** with many agents or larger learning
  rates.

**Remaining columns**
- Reactive / Pred→beh: yes.
- C/D: decentralized.
- Guarantee: dynamics only — no coverage, no collision guarantee.

**Grid limitations.** A stylized model. Relevance [own interpretation]: it
is evidence that mutual adaptation can be unstable as N grows. That cuts
against "N individually calibrated predictors give stable system
behaviour".

### P5. Mahrous & Di Pietro — "The Reflexivity Threshold: A Phase Transition for Multi-Agent Performative Prediction" [FT]

**Bibliographic data**
- arXiv 2610.29577 v1, 21 Oct 2026. Preprint, no venue.

**Result.** A reflexivity matrix Γ defines the threshold:
- **ρ(Γ) < 1**: geometric convergence to a unique stable equilibrium.
- **ρ(Γ) > 1**: there exist instances where *any* learner using local
  information suffers linear cumulative loss.

**Remaining columns**
- Reactive / Pred→beh: yes.
- C/D: decentralized, local information.
- Coverage / safety: no.

**Grid limitations.** Strongly convex losses and continuous parameters.

**Relevance [own interpretation].** This is the closest *theoretical*
template for a "mutual prediction stability threshold". It is a strong
competitor for any theory contribution on this direction. It is recent
(two months old) and not peer-reviewed.

## Area 3 — Decision-dependent and adaptive conformal prediction

### P6. Gibbs & Candès — "Adaptive Conformal Inference Under Distribution Shift" (ACI) [FT]

**Bibliographic data**
- arXiv 2106.00170 v3.
- Venue NeurIPS 2021 [NV] (not checked in Crossref this stage).

**Guarantee.** Proposition 4.1: for **any** sequence,

  |(1/T)Σ err_t − α| ≤ (max{α₁, 1−α₁}+γ)/(γT).

This is **TA** (time-averaged). Individual steps can be miscovered
arbitrarily often in bursts, as long as the long-run average is correct.

**Remaining columns**
- Reactive: no agent model.
- Pred→beh: allowed implicitly, because the guarantee is
  sequence-agnostic.
- C/D: single predictor.
- Coll.: no.

### P7. Lekeufack, Angelopoulos, Bajcsy, Jordan, Malik — "Conformal Decision Theory" (CDT) [FT, Stage 2]

**Bibliographic data**
- arXiv 2310.05921 v3.
- ICRA 2024, DOI 10.1109/icra57147.2024.10610041 [META].

**Guarantee.** Average realized risk ≤ ε + O(1/T) for an arbitrary
(adversarial) sequence. Type: **TA** on risk, not on coverage.

**Remaining columns**
- Reactive: the humans/agents can be arbitrary.
- Pred→beh: allowed.
- C/D: single decision maker.
- Coll.: no per-step guarantee.

### P8. Dixit, Lindemann, Wei, Cleaveland, Pappas, Burdick — "Adaptive Conformal Prediction for Motion Planning among Dynamic Agents" [FT, Stage 2]

**Bibliographic data**
- arXiv 2212.00278.
- L4DC 2023 [ABS — Consensus record].

**Guarantee.** ACI-type **TA** coverage, so safety is also only on
average.

**Remaining columns**
- Reactive: agents assumed not to react to the ego (Stage 2 finding).
- C/D: single robot, MPC.

### P9. Choi, Jung, Lee, Park — "Online Conformal Shielding: Safe Adaptation under Coupled Distribution Shifts" [FT]

**Bibliographic data**
- arXiv 2612.10763 v1, 7 Dec 2026. Preprint.

**Problem and guarantee.** A single agent adapts online. The paper gives a
high-probability bound on the realized **average** safety cost among
executed actions. The bound holds against a non-anticipating adaptive
adversary, and it explicitly covers **coupled exogenous and endogenous
(decision-dependent) shift**.

**Remaining columns**
- Reactive: environment can adapt to the agent.
- Pred→beh: **yes**.
- C/D: single agent.
- Guarantee type: TA (high-probability, average).
- Coll.: not per step.
- Prog.: no.

**Relevance [own interpretation].** A strong competitor on the
"decision-dependent CP safety" axis. It is single-agent and its
experiments are not on grids (VLA/ManiSkill, Safety-Gymnasium).

## Area 4 — Conformal prediction for reactive agents (interactive CP)

### P10. Binny & Dixit — "Who Moved My Distribution? Conformal Prediction for Interactive Multi-Agent Systems" [FT, Stage 2]

**Bibliographic data**
- arXiv 2511.11567 v1, 14 Nov 2025.
- Crossref title search found no DOI [META-negative].

**Problem.** Endogenous distribution shift: the ego's plan changes the
others' behaviour.

**Method and guarantee**
- Iterative CP: calibrate, re-plan, re-collect, repeat until a fixed point.
- Coverage holds at the fixed point. It is M per-time, combined over the
  horizon.
- Contraction requires L_MPC·L_CP < 1.

**Remaining columns**
- Reactive: **yes**.
- Pred→beh: **yes**.
- C/D: ego-centric. Multi-agent examples are discussed.
- Coll.: probabilistic, conditional on MPC feasibility.

**Progress evidence**
- Baseline CP *deadlocked* in Case I.
- In a 3-agent case "the fixed-point for ICP is unstable".

**Grid limitations.**
- Lipschitz/contraction arguments do not transfer directly to discrete
  action sets [own deduction].
- The 3-agent instability is direct evidence that the N-agent mutual case
  is hard.

### P11. Mirzaeedodangeh, Shekhtman, Matni, Lindemann — "Safe Planning in Interactive Environments via Iterative Policy Updates and Adversarially Robust Conformal Prediction" [FT, Stage 2]

**Bibliographic data**
- arXiv 2511.10586 v2 (4 May 2026).
- L4DC 2026, PMLR 331, pp. 678–704 [SEC — MA-ICP's reference list].

**Method.** Adversarially robust CP absorbs the policy-induced shift. This
needs Lipschitz constants of the environment response f_Y, and a feasible
planner.

**Guarantee.** Per-episode, **J** over the horizon, under an open-loop
episodic iteration.

**Remaining columns**
- Reactive: **yes**.
- Pred→beh: **yes**.
- C/D: single ego.
- Coll.: probabilistic, conditional on feasibility.
- Prog.: no.

**Grid limitations.** Lipschitz response models are ill-defined for
discrete moves [own deduction].

### P12. Cherenson & Panagou — "Distributed Interactive Conformal Prediction for Multi-Agent Systems" (MA-ICP) [FT, Stage 2]

**Bibliographic data**
- arXiv 2611.29037 v1, 21 Nov 2026. Preprint.

**Method.**
- **Distributed**: every agent calibrates on the others.
- Score sensitivity κ bounds how much policy updates shift the scores.

**Guarantee.** Calibration-conditional (**CC**), per agent class, episodic
iteration.

**Remaining columns**
- Reactive: **yes**.
- Pred→beh: **yes**.
- C/D: **decentralized/distributed**.
- Coll.: probabilistic, per agent; conditional on planner feasibility.
- Prog.: not established (Stage 2 reading).

**Relevance [own interpretation].** This is the **closest competitor**.
It already covers "distributed agents mutually predicting each other with
CP". What remains is the discrete grid setting, the system-level (all
agents × horizon) composition, and progress.

### P13. Huang, Ji, Zhang, Pouria, Driggs-Campbell, Dong — "Interaction-aware Conformal Prediction for Crowd Navigation" [FT, Stage 2]

**Bibliographic data**
- arXiv 2502.06221.
- Springer Proceedings in Advanced Robotics, 2025, DOI
  10.1007/978-3-032-09967-9_19 [META].

**Method and guarantee.** Calibration is conditioned on the robot's plan,
using a simulator. Type: M.

**Remaining columns**
- Reactive: yes (crowd reacts).
- Pred→beh: yes.
- C/D: single robot.
- Coll.: no guarantee.

**Stated limitation.** Higher coverage "may cause excessively constrained
conditions … infeasible solutions". This shows the safety–progress
tension.

### P14. Wang, Feng, Chen, Gao, Yin — "Chance-Constrained Neural MPC under Uncontrollable Agents via Sequential Convex Programming" [FT, Stage 2]

**Bibliographic data**
- arXiv 2504.03293 v3.
- Nonlinear Analysis: Hybrid Systems 2026, DOI
  10.1016/j.nahs.2026.101751 [META].

**Method and guarantee.** Region-wise robust CP; iterative
predict–plan–recalibrate loop. Type: M/J per region.

**Remaining columns**
- Reactive: **yes**, but there is a **single** uncontrollable agent in the
  theory.
- Pred→beh: yes.
- C/D: single ego.
- Coll.: probabilistic.

**Progress.** The paper calls the circular dependency a "logical
deadlock". It ensures finite termination with a fallback.

### P15. Huriot & Sibai — "Safe Decentralized Multi-Agent Control using Black-Box Predictors, Conformal Decision Policies, and Control Barrier Functions" [FT, Stage 2]

**Bibliographic data**
- arXiv 2409.18862 v4.
- ICRA 2025 [ABS — Consensus record].

**Method and guarantee.** CDT-adapted CBF margins. Type: **TA** risk.

**Remaining columns**
- Reactive: other agents also run controllers, so yes.
- Pred→beh: yes.
- C/D: **decentralized**.
- Coll.: not per-step guaranteed — average-risk only.
- Prog.: not addressed beyond experiments.
- Setting: continuous.

## Area 5 — Joint/simultaneous coverage

### P16. Cleaveland, Lee, Pappas, Lindemann — "Conformal Prediction Regions for Time Series using Linear Complementarity Programming" [FT]

**Bibliographic data**
- AAAI 2024, DOI 10.1609/aaai.v38i19.30089.
- arXiv 2304.01075.

**Method and guarantee.** A max-normalized score over the horizon gives
**J** coverage over T steps, less conservative than a union bound.
Requires exchangeable trajectories.

**Remaining columns.** Non-reactive. No agents and no collision.

### P17. Sun & Yu — "Copula Conformal Prediction for Multi-step Time Series Forecasting" (CopulaCPTS) [FT]

**Bibliographic data**
- ICLR 2024; arXiv 2212.03281.

**Guarantee.** **J** over horizon steps via an empirical copula.

**Remaining columns.** Exchangeable, non-reactive, single series.

### P18. Yu, Zhao, Yin, Lindemann — "Signal Temporal Logic Control Synthesis among Uncontrollable Dynamic Agents with Conformal Prediction" [FT]

**Bibliographic data**
- Automatica 2026, DOI 10.1016/j.automatica.2025.112616.
- arXiv 2312.04242.

**Guarantee.** **J** over agents *and* times (normalized region).

**Remaining columns**
- Reactive: **no**. The paper states verbatim: "D does not depend on x".
- C/D: centralized ego.
- Coll.: STL satisfaction with probability ≥ 1−δ, if the optimization is
  feasible.

### P19. Kuipers, Tumu, Yang, Kazemi, Mangharam, Paoletti — "Conformal Off-Policy Prediction for Multi-Agent Systems" (MA-COPP) [FT]

**Bibliographic data**
- CDC 2024, DOI 10.1109/CDC56724.2024.10886791.
- arXiv 2403.16871.

**Problem.** Non-ego agents follow a fixed behavioural policy π^b(·|X_t).
The ego switches to a known target policy. A density-ratio
over-approximation gives a joint prediction region (JPR). Type: **M**
coverage of the JPR.

**Remaining columns**
- Reactive: partially — the others' policy is conditioned on the state, so
  they respond via the state.
- Pred→beh: through the state only.
- C/D: ego.
- Coll.: no.

## Area 6 — Multi-agent reachability calibration

### P20. Muthali, Shen, Deglurkar, Lim, Roelofs, Faust, Tomlin — "Multi-Agent Reachability Calibration with Conformal Prediction" [FT]

**Bibliographic data**
- CDC 2023, DOI 10.1109/cdc49753.2023.10383723.
- arXiv 2304.00432.

**Guarantee.** Total miscoverage over N agents. The combination uses the
fact that "the N agents act independently" (line 371) and conditional
independence of behaviour (lines 1074–1089). It is asymptotic (rolling
recalibration).

**Remaining columns**
- Reactive: **no**, by assumption.
- C/D: ego/observer.
- Coll.: no.

**Relevance [own interpretation].** The independence assumption is exactly
what mutual reaction breaks.

### P21. Vlahakis, Lindemann, Dimarogonas — "Conformal Data-driven Control of Stochastic Multi-Agent Systems under Collaborative Signal Temporal Logic Specifications" [FT]

**Bibliographic data**
- CDC 2025, DOI 10.1109/cdc57313.2025.11312039.
- arXiv 2504.04615.

**Setting and guarantee.** Cooperative stochastic multi-agent system.
Conformal tubes per agent, combined across agents for collaborative STL.
The noise is exogenous (not decision-dependent). Type: J over the team.

**Remaining columns**
- Reactive: cooperative; controlled jointly.
- C/D: distributed control synthesis.
- Coll.: STL with probability.

**Grid limitations.** Continuous stochastic linear dynamics.

## Area 7 — Prediction-informed safety margins

- **P22. Lindemann et al. — "Safe Planning in Dynamic Environments Using
  Conformal Prediction"** [ABS].
  - IEEE RA-L 2023 (Consensus record).
  - Template result: if the MPC constraints with CP margins are feasible,
    the safety probability is ≥ 1−δ.
  - Non-reactive agents.
- **P23. Strawn et al. — "Conformal Predictive Safety Filter for RL
  Controllers in Dynamic Environments"** [ABS].
  - IEEE RA-L 2023.
  - Single robot, non-reactive pedestrians (per the abstract).
- **P24. "Prediction-to-Margin Safe Motion Planning with Conformal
  Calibration and Out-of-Distribution…"** [META only].
  - ISRIMT 2026, DOI 10.1109/isrimt72363.2026.11808605.
  - Content not verified.
- **P25. Navsalkar et al. — "Data-Driven Risk-sensitive Model Predictive
  Control for Safe Navigation in Multi-Robot Systems"** [ABS].
  - ICRA 2023.
  - Each robot treats the others as uncertain obstacles.
  - Wasserstein distributionally robust CVaR constraints, from empirical
    prediction errors collected during execution.
  - Distributed/decentralized; continuous.
  - Guarantee type beyond the abstract: [NV].

## Area 8 — Decentralized MAPF/multi-robot with uncertainty-aware safety

### P26. Strawn, Phan, Wang, Ayanian, Koenig, Lindemann — "Multi-Agent Path Finding Among Dynamic Uncontrollable Agents with Statistical Safety Guarantees" (CP-Solver) [FT]

**Bibliographic data**
- arXiv 2507.22282 v1. No peer-reviewed venue found.

**Setting.** Grid MAPF with learned predictions of uncontrollable agents.

**Guarantee.** **J**:
- the bound is Prob(no collision ∀t, ∀a∈A, ∀b∈U) ≥ 1−δ;
- it holds for one-shot MAPF;
- it assumes "D_B̃ is independent of any controlled agents" (line 294).

**Remaining columns**
- Reactive: **no**, by assumption.
- C/D: **centralized** (ECBS).
- Prog.: lifelong RHCR is "occasionally deadlocking" (line 561); mitigated
  by pausing an agent.

**Relevance [own interpretation].** This is the closest *discrete-grid*
competitor. The direction differs on three axes: reactive, decentralized,
and mutual prediction.

### P27. Okumura et al. — PIBT and Causal-PIBT [FT]

Analysed separately in `pibt_communication_analysis.md`.
- Reactive: yes — agents coordinate.
- C/D: decentralizable.
- Uncertainty: none. There is no prediction-uncertainty model.

### P28. Zhang et al. — "Learning Verified Safe Neural Network Controllers for Multi-Agent Path Finding" [ABS]

**Bibliographic data**
- AAAI 2025 (Consensus record).

**Abstract content.** Decentralized CBFs plus formal-verification-guided
retraining give a "verified safety guarantee". Experiments are shape
formation and UAV simulations (continuous).

**Limitation of our check.** Whether a grid or a learned prediction of
others is involved is [NV].

### P29. Vyaltsev et al. — "Decentralized Master-Mind: Joint Action Refinement through Iterative Intent Denoising in Multi-Agent Pathfinding" [ABS]

**Bibliographic data**
- arXiv 2026 (Consensus record).

**Abstract content.** It states that "independently sampling from
per-agent distributions can recombine locally valid choices into
incompatible joint actions … even when the per-agent action distributions
are learned correctly". Its remedy is communication rounds.

**Remaining columns.** Grid MAPF. No safety guarantee is claimed in the
abstract.

**Relevance [own interpretation].** This is the *empirical/learning*
statement of the simultaneous-decision problem (Task 2, §C/D). It is
prior art for the motivation.

### P30. Şenbaşlar et al. — "DREAM: Decentralized Real-Time Asynchronous Probabilistic Trajectory Planning for Collision-Free Multirobot Navigation in Cluttered Environments" [ABS]

**Bibliographic data**
- IEEE T-RO 2024.

**Abstract content**
- Interactive dynamic obstacles.
- Accounts for prediction inaccuracy.
- Handles "asynchronous planning between teammates and message delays,
  drops, and reorderings".

**Setting.** Continuous. Guarantee type [NV].

### P31. Vielmetti et al. — "R3R: Decentralized Multi-Agent Collision Avoidance with Infinite-Horizon Safety" [ABS]

**Bibliographic data**
- arXiv 2025.

**Abstract content.** Asynchronous, range-limited communication, with
"infinite-horizon safety guarantees".

**Remaining columns.** Deterministic (no prediction uncertainty in the
abstract); continuous Dubins vehicles.

### P32. El Yamani et al. — "Decentralized Safe Multi-Agent Reinforcement Learning via Predictive Shielding" [ABS]

**Bibliographic data**
- arXiv 2026.

**Abstract content.** Decentralized predictive shielding, plus a
communication-free protocol to mitigate livelock.

**Remaining columns.** Formal guarantee type [NV].

### P33. Zhu et al. — interaction-aware predictions and B-UAVC [ABS]

**Papers**
- "Learning Interaction-Aware Trajectory Predictions for Decentralized
  Multi-Robot Motion Planning in Dynamic Environments" — RA-L 2021.
- "Decentralized probabilistic multi-robot collision avoidance using
  buffered uncertainty-aware Voronoi cells" (B-UAVC) — Autonomous Robots
  2022.

**Abstract content**
- RA-L 2021: learned interaction-aware predictions of neighbours replace
  communication.
- B-UAVC: chance-constrained safe regions under localization/sensing
  noise.

**Setting.** Continuous; the uncertainty is not decision-dependent
calibration.

### P34. Classical MAPF under execution uncertainty [ABS]

- **Ma, Kumar, Koenig — "Multi-Agent Path Finding with Delay
  Probabilities"** (MAPF-DP), AAAI 2017.
- **Atzmon et al. — "Robust Multi-Agent Path Finding and Executing"**, JAIR
  2020.
- **Shahar et al. — "Safe Multi-Agent Pathfinding with Time
  Uncertainty"**, JAIR 2021.

All three are grid/graph settings with **stochastic delays**: execution
uncertainty, not prediction uncertainty about other decision makers. They
are centralized planning followed by execution policies.

### P35. Ballotta et al. — "Safe Distributed Control of Multi-Robot Systems With Communication Delays" [ABS]

**Bibliographic data**
- IEEE TVT 2025.

**Abstract content.** Distributed CBF plus a predictor of neighbour states
from delayed data (age-of-information).

**Remaining columns.** Continuous. Guarantee type [NV].

### P36. HiRiSC (Shen et al., MST 2026)

[META only] — see `hirisc_verification.md`.

---

## Summary table

| # | Paper | Reactive | Pred→beh | C/D | Guarantee type | Coll. guar. | Prog. | Grid | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| P1 | Perdomo | pop. | yes | – | convergence | – | – | no | FT |
| P2 | Fannjiang | – | input side | – | M (weighted) | – | – | no | FT |
| P3 | Narang | yes | yes | D | convergence | – | – | no | FT |
| P4 | Piliouras–Yu | yes | yes | D | dynamics/chaos | – | – | no | FT |
| P5 | Reflexivity Thr. | yes | yes | D | threshold ρ(Γ) | – | – | no | FT |
| P6 | ACI | – | any seq. | – | TA | – | – | no | FT |
| P7 | CDT | any | any | single | TA risk | avg | – | no | FT |
| P8 | Dixit | no | no | single | TA | avg | – | no | FT |
| P9 | OCS | adaptive | yes | single | TA (HP) | avg | – | no | FT |
| P10 | Binny | yes | yes | ego | M at fixed pt | cond. | deadlock seen | no | FT |
| P11 | Mirzaeedodangeh | yes | yes | ego | J/episode | cond. | – | no | FT |
| P12 | MA-ICP | yes | yes | **D** | CC per class | cond. | NV | no | FT |
| P13 | Huang ICP | yes | yes | ego | M | – | infeas. noted | no | FT |
| P14 | Wang | yes (1) | yes | ego | M/J | cond. | "logical deadlock" | no | FT |
| P15 | Huriot | yes | yes | **D** | TA risk | avg | – | no | FT |
| P16 | Cleaveland | – | – | – | J (time) | – | – | – | FT |
| P17 | CopulaCPTS | – | – | – | J (time) | – | – | – | FT |
| P18 | Yu STL | **no** | no | C | J (agents×time) | cond. | – | no | FT |
| P19 | MA-COPP | via state | via state | ego | M (JPR) | – | – | no | FT |
| P20 | Muthali | **no** (indep.) | no | obs. | total over N, asympt. | – | – | no | FT |
| P21 | Vlahakis | coop. | no | dist. | J team | cond. | – | no | FT |
| P26 | CP-Solver | **no** | no | **C** | J (agents×time) | one-shot | deadlock (lifelong) | **yes** | FT |
| P27 | PIBT/Causal-PIBT | yes | n/a | D(local comm.) | none (determ.) | yes (determ.) | reachability | **yes** | FT |
| P29 | DMM | yes | – | D + comm. | none | – | – | **yes** | ABS |
| P30 | DREAM | interactive | – | D async | NV | NV | – | no | ABS |
| P31 | R3R | – | – | D async | determ. ∞-horizon | yes | – | no | ABS |

**Bottom line [own interpretation]**
- No verified paper combines all four of:
  1. mutually reactive agents with decision-dependent shift;
  2. decentralized decisions;
  3. a discrete grid with simultaneous moves;
  4. a system-level (all agents × horizon) guarantee, together with
     progress.
- Each element exists separately, often in strong recent work:
  - 1+2: MA-ICP;
  - 3+4 without 1+2: CP-Solver;
  - stability theory for 1: the Reflexivity Threshold;
  - grid + 2, deterministic: PIBT.
- Read Task 5 (`counter_evidence.md`) before treating this as a gap. The
  combination of keywords being absent is **not** sufficient.

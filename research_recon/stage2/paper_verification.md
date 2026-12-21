# Stage 2: Focused verification of the priority papers

Date of inspection: 2026-12-21. No algorithm design and no experiments were done. No code was executed; repositories were read only.

## Claim classes

Same as Stage 1 (`../README.md`):

| Tag | Meaning |
|---|---|
| **[FT]** | Full-text verified: I read the passage in the version named. |
| **[AB]** | Abstract verified only. |
| **[MD]** | Metadata only (title, venue, DOI). |
| **[RV]** | Repository verified: read in the official code at the commit named. |
| **[NV]** | Not verified. |
| **[I]** | My own interpretation, not a claim made by the paper. |

"The paper does not state X" means I searched the full text I had and did not find it. It does **not** mean X is false.

## Access status

| # | Paper | Text inspected | Version | Repository inspected |
|---|---|---|---|---|
| 1 | HiRiSC (Shen et al., Meas. Sci. Technol. 2026, DOI 10.1088/1361-6501/ae891d) | **Abstract only.** No arXiv or author copy found. Crossref licence is "iop-standard" (subscription); the accepted manuscript is under embargo (published 2026-07-23). Host iopscience.iop.org is not allowed in this environment; I did not request it because a subscription text would not be served anyway. | – | None given in the abstract [AB]; none found |
| 2a | CS-PIBT (Veerapaneni et al., ICAPS 2024, DOI 10.1609/icaps.v34i1.31522) | Full text | arXiv 2403.20300v1 | No repository URL in the paper [FT]; none found |
| 2b | Work Smarter (Veerapaneni et al., ICRA 2025, DOI 10.1109/icra55743.2025.11128836) | Full text | arXiv 2409.14491v1 | No own repository URL in the paper [FT] |
| 3 | Huriot & Sibai (ICRA 2025, DOI 10.1109/icra55743.2025.11128015) | Full text | arXiv 2409.18862v4 | None given |
| 4 | DHC-R (Savinov & Yakovlev, ICR 2023, LNCS, DOI 10.1007/978-3-031-43111-1_14) | **Not the LNCS paper.** I read the author's thesis (`Thesis.pdf`, shipped in the official repository). The LNCS abstract and BibTeX are in the repository README. | Thesis in repo commit 1838049 | acforvs/dhc-robust-mapf @ 183804942e61 (2023-11-09) |
| 5 | Forecast-MAPF (Shi, Chi & Chen, IROS 2026, DOI 10.1109/iros61738.2026.11777561, pp. 15264–15271) | **Abstract only** (IEEE subscription; no arXiv found). The arXiv candidates from Stage 1 (2409.03881, 2406.08113) are **different papers**: "MAPF for Mixed Autonomy Traffic Coordination" and "Valeo4Cast". | – | Kuioma/Forecast-MAPF @ 628ca37d1f10 (2026-06-21) |
| 6 | Dixit et al. (L4DC 2023; venue from Consensus record [MD], not checked against PMLR) | Full text | arXiv 2212.00278v1 (PMLR template "vol XX") | – |
| 7 | When to Switch (Skrynnik et al., IEEE TNNLS, DOI 10.1109/tnnls.2023.3303502) | **Abstract only.** No arXiv version found (arXiv author search for Skrynnik lists no such title). | – | Cognitive-AI-Systems/when-to-switch @ 65410008281b (2026-12-06). AIRI-Institute/when-to-switch @ b70a9eff is now only a pointer README. |
| 8 | MAPF-World (Yang et al., RA-L 2026, DOI 10.1109/lra.2026.3726342) | Full text | arXiv 2508.12087v3 (accepted version) | Paper's URL github.com/Fibonaccirabbit/MPAF-World returned **HTTP 403** to anonymous access (private or removed). Not inspected. |

### Additional Gap 1 papers found in this stage (full text unless stated)

| Paper | Version |
|---|---|
| Lekeufack et al., Conformal Decision Theory (ICRA 2024) | arXiv 2310.05921v3 |
| Binny et al., "Who Moved My Distribution?" (2025, arXiv) | arXiv 2511.11567v1 |
| Mirzaeedodangeh et al. (L4DC 2026 per Consensus record [MD]) | arXiv 2511.10586v2 |
| Cherenson & Panagou, MA-ICP (2026, arXiv) | arXiv 2611.29037v1 |
| Huang et al., Interaction-aware CP for crowd navigation (2025) | arXiv 2502.06221v1 |
| Wang et al., Chance-constrained neural MPC (Nonlinear Anal. Hybrid Syst. 2026 per record [MD]) | arXiv 2504.03293v3 |
| Kuipers et al. MA-COPP (CDC 2024); Muthali et al. (CDC 2023); Yu et al. (Automatica 2025) | **Abstract only** |

PDF SHA-256 prefixes are listed in `data/access_log.md`.

---

## 1. HiRiSC (Shen et al., 2026)

**Every statement below is [AB]**: from the abstract in the Consensus record (`../data/consensus_search_records.jsonl`). Nothing is full-text verified.

| Field | What can be stated |
|---|---|
| Problem formulation | "Decentralised multi-agent path finding in congested and obstacle-rich environments", with partial observation, limited bandwidth and bounded per-step computation [AB]. One-shot or lifelong is not stated in the abstract [NV]. |
| Observation and communication | Partial observation within a "feasible visibility mask". Learned sparse communication (hypergraph priors plus Gumbel-Softmax adjacency, "STAGE-Comm"), with direction-sensitive gating [AB]. Exact message content and timing: [NV]. |
| Prediction or uncertainty model | A "congestion look-ahead signal" (VPG-HCHD) and "CFL-clamped congestion risk shaping" [AB]. Nothing in the abstract indicates calibrated uncertainty or trajectory prediction of others [AB]. Details [NV]. |
| Conflict detection and resolution | "A bounded execution cascade that combines a constant-time shield, priority inheritance with backtracking-based local arbitration, and short-horizon TE-A* repair under reservation constraints" [AB]. Whether arbitration is centralized or message-based: [NV]. |
| Safety guarantees | None stated in the abstract. Whether the shield is claimed to guarantee collision-freedom, and under what conditions: [NV]. |
| Do others react to the controlled agent? | All agents run the same framework; the reactions are implicit in learned communication and arbitration [AB/I]. No uncontrolled agents are mentioned [AB]. |
| Reported robustness | "Stable performance under bandwidth limits, packet loss up to 20%, and effective-speed and sensing heterogeneity" [AB]. Loss model and metrics: [NV]. |
| What it does not address | **Cannot be determined without the full text.** I do not infer limitations from the abstract. |
| Repository | None given in the abstract; none found. |

**Bearing on the gaps.** This is the closest abstract-level match to Gap 3 (shield + PIBT-like arbitration in learned decentralized MAPF) and to Gap 5 (packet loss up to 20%). **Its full text is the most important unread item in Stage 2.**

---

## 2a. CS-PIBT: "Improving Learnt Local MAPF Policies with Heuristic Search" (ICAPS 2024)

| Field | Finding |
|---|---|
| Problem formulation | One-shot MAPF on 4-connected grids with vertex and edge collisions. Objective: success rate and flowtime (sum of path lengths until each agent rests at its goal) [FT]. |
| Observation and communication | Learned local 1-step policies p(a \| O_i) [FT]. For the authors' own policy π_s: six 9×9 channels (local map, own backward-Dijkstra (BD) heatmap, **BD heatmaps of the 4 closest agents**); "no inter-agent graph neural network or communication structure" [FT]. Neighbour BD heatmaps implicitly encode their goals [I]. Also applied to MAGAT, which uses GNN communication [FT]. |
| Prediction or uncertainty model | None. The full action distribution of each agent is used as a preference ordering for PIBT [FT]. |
| Conflict detection and resolution | CS-PIBT: PIBT run on the learned action distributions, with priority inheritance and backtracking. Dynamic priorities as in Okumura et al. (high for agents far from goal, zero at goal) [FT]. Optional LaCAM wrapper: depth-first search over joint configurations, with CS-PIBT as the configuration generator [FT]. |
| Safety guarantees | CS-PIBT returns a collision-free 1-step joint action, as PIBT does [FT, by construction of PIBT]. LaCAM + learned policy is "theoretically complete" [FT]. The paper states: "We note there currently exists no decentralized MAPF method that ensures completeness" [FT]. |
| Decentralization claim | "PIBT can be decentralized (Okumura et al. 2022), and CS-PIBT is decentralized similarly to CS-Naive in that only colliding agents need to coordinate" [FT]. LaCAM "does require a centralized search effort" [FT]. No message protocol, delay or loss model is specified [FT: not stated]. Experiments run as a single process (C++ CS-PIBT, 0.05 ms per call for 200 agents) [FT]. Whether the decentralized version was implemented: not stated [FT]. |
| Do others react? | Yes, mechanically: lower-priority agents are pushed by inheritance [FT]. There is no model of *uncontrolled* or non-compliant agents [FT: not stated]. |
| What it does not address (from the paper) | The paper states nothing about communication failure, uncontrolled agents, lifelong MAPF or calibrated uncertainty [FT: not stated]. It notes that learned policies, CS-PIBT and LaCAM "would be promising" in other settings, without testing them [FT]. |
| Repository | No URL in the paper; none found [NV]. |

## 2b. "Work Smarter Not Harder" (ICRA 2025)

| Field | Finding |
|---|---|
| Problem formulation | One-shot MAPF on nearly the full MovingAI benchmark [FT]. Large-scale imitation learning (700k+ examples) from a heuristic-search solver [FT]. |
| Observation and communication | 9×9 field of view (R = 4). GNN communication with at most M nearest agents inside the FoV; "if all agents are outside of an agent's FOV, the agent will have no edges and act independently" [FT]. Standard inputs include the BD heuristic [FT]. |
| Neighbour goals | "We tried inputting information about other agents' goal locations (via a goal image) but found it did not improve model performance" [FT]. Numbers are not given in that sentence [FT]. |
| Prediction or uncertainty | None [FT]. |
| Conflict resolution | CS-PIBT applied to the learned action distribution. Other modifications to CS-PIBT in this paper: [NV], not checked in detail. "Since PIBT is decentralized as it only requires agents in collision to communicate, using CS-PIBT retains the decentralized property of the model" [FT]. |
| Guarantees | Not claimed for the learned policy. Learned MAPF solvers "have no guarantees" [FT, related-work statement]. |
| Main finding | Large-scale imitation learning *without* a smart shield performed poorly; with CS-PIBT, simple imitation learning is competitive. 1-step collisions are the bottleneck [FT]. Failure modes: an agent resting at its goal blocks others; congestion in bottlenecks [FT]. |
| What it does not address | Communication loss, uncontrolled agents and calibrated uncertainty are not discussed [FT: not stated]. |
| Repository | Not given [FT]. |

---

## 3. Huriot & Sibai: "Safe Decentralized Multi-Agent Control using Black-Box Predictors, Conformal Decision Policies, and CBFs" (ICRA 2025)

| Field | Finding |
|---|---|
| Problem formulation | Continuous-time, control-affine ego dynamics ẋ = f(x) + g(x)u. A pairwise collision-avoidance zeroing CBF h(x_i, x_j). A reference controller that need not be safe. Design a controller that "adapts its safety constraints based on prediction errors while following its reference controller" [FT]. |
| Observation and communication | **No communication** ("Because of the absence of communication…"). Every τ seconds a sensor accurately samples the past trajectories of agents in range. Agents out of range are assumed far enough to ignore [FT]. |
| Prediction or uncertainty model | Black-box predictor of neighbours' trajectories for the next τ seconds [FT]. Uncertainty is handled by **conformal decision theory (CDT)**, not prediction sets. A scalar conformal variable λ is added as slack in every CBF constraint. It is updated by λ_{k+1} = λ_k + η(ε − l_k), where the loss l_k is the worst-case (over agents and time) squashed gap between the predicted and true CBF constraint [FT]. |
| Conflict detection and resolution | Per-agent CBF-QP that minimises ‖u − u_ref‖ subject to the λ-adjusted constraints. Only the ego's control is chosen; there is no negotiation [FT]. |
| Guarantees and exact conditions | Theorem 3: a long-run **average-loss** bound ε + (λ_1 − λ_safe + η)/(ηK′) "for any realization of the data". Conditions [FT]: (i) Assumption 1: ∂h/∂x_j bounded, α Lipschitz; (ii) **Assumption 2: bounded prediction error**, value bound E_v and derivative bound E_d exist (possibly unknown); (iii) **Assumption 3: the QP is feasible**; (iv) λ_1 ≥ λ_safe − η. The authors state: "our approach does not guarantee collision avoidance, but a bound on the average loss … that is a surrogate for the average number of CBF constraint violations" [FT]. |
| Do others react? | The guarantee is over arbitrary sequences of (prediction, ground truth). So it does **not** require that others are non-reactive [FT for the "any realization" statement; I for its implication for reactivity]. The paper does not discuss reactivity [FT: not stated]. Experiments: **one** virtual robot among *recorded* Stanford Drone Dataset pedestrians, who cannot react to it [FT]. |
| What it does not address (from the paper) | Collision-avoidance guarantees (explicitly excluded). QP feasibility is assumed: in the experiments it held only for η ≤ 1 [FT]. Multiple simultaneously adapting robots are not evaluated [FT: not stated]. |
| Repository | None given. The implementation builds on the CDT code [FT]. |

---

## 4. DHC-R (Savinov & Yakovlev, 2023)

The source is the author's thesis in the official repository, not the LNCS paper. The thesis and the LNCS abstract describe the same method (README BibTeX abstract [RV]). Page-level equivalence with the LNCS version: [NV].

| Field | Finding |
|---|---|
| Problem formulation | One-shot partially observable MAPF (PO-MAPF) as a decentralized Markov decision process; decentralized RL [FT-thesis]. |
| Observation | Field of view with 6 channels: agents mask, obstacles mask, 4 heuristic-direction channels [FT-thesis]. |
| Communication | DHC broadcast. Each agent sends its encoded observation to every agent in its FoV; the receiver keeps the 2 nearest neighbours, processed by 2 attention+GRU blocks [FT-thesis]. Config `max_comm_agents: 3` (including self) [RV]. |
| Failure model | DHC-R: "During training, there is a 30% chance of disabling the communication block" [FT-thesis]. In the code, one `random.random()` draw per time step gates the whole communication block for the batch (`comm_enabled_prob: 0.7`, `pathfinding/models/dhc/model.py` lines 272–276) [RV]. This is **whole-step, all-agent dropout**, not per-link packet loss [RV/I]. Evaluation covers only **complete** message loss ("message passing was not allowed at all") [FT-thesis]. |
| Prediction or uncertainty | None [FT-thesis]. |
| Conflict resolution | The environment resolves collisions: `environment.py` step() assigns collision rewards and reverts colliding agents to their previous positions (lines 366–440) [RV]. |
| Guarantees | None claimed [FT-thesis: not stated]. |
| Do others react? | All agents run the same learned policy. No uncontrolled agents [FT-thesis]. |
| Results reported | Under complete message loss, DHC-R improves individual success rate over DHC, e.g. about 20% on small maps at density 0.1 and nearly 10% on 20×20 at density 0.3 [FT-thesis; numbers not re-derived]. |
| Stated future work | "Explore the effectiveness of these modifications under varying degrees of message loss or replicate the proposed empirical setup for other state-of-the-art MAPF algorithms" [FT-thesis]. |

---

## 5. Forecast-MAPF (Shi, Chi & Chen, IROS 2026)

The paper is **abstract only** [AB]; the repository was inspected [RV].

| Field | Finding |
|---|---|
| Problem formulation | MAPF on POGEMA; learned via imitation from expert data [AB]. Expert solver LaCAM; 90% maze, 10% random maps (README) [RV]. |
| Prediction model | A decoder-only Transformer with learnable action queries predicts **multi-step future actions**, motivated by "shortcut learning … from greedy-action dominance". Noise injection into expert data for robustness [AB]. |
| Communication | "Use the model-predicted action sequence for inter-agent communication" [AB]. In the code, each neighbour token carries `relative_goal`, `previous_actions`, `next_action` (greedy cost-to-go directions) and `predict_next_action` [RV, `gpt/inference.py` lines 96–160]. Default `predict_next_action = False`, i.e. the greedy action is shared instead of the predicted one (config comment) [RV]. Which setting the paper's results use: [NV]. |
| Information access in code | Inference reads `global_xy`, `global_target_xy` and `global_obstacles` of all agents. Neighbours are restricted to |Δ| ≤ 5 and 13 agents; their exact goals are included [RV]. Messages are passed instantly, with no delay or loss model [RV]. |
| Conflict resolution | Evaluation configs use POGEMA `collision_system: soft` [RV, `eval_configs/*/*.yaml`]. In POGEMA (commit a655e6a), `soft` makes the **environment** revert edge-swaps and vertex conflicts to waits, cascading [RV]. |
| Uncertainty, guarantees | Nothing in the abstract [AB]; nothing in the inference code [RV]. Paper content: [NV]. |
| What it does not address | **Cannot be stated from the paper** (abstract only). |

---

## 6. Dixit et al.: "Adaptive Conformal Prediction for Motion Planning among Dynamic Agents" (L4DC 2023)

| Field | Finding |
|---|---|
| Problem formulation | A deterministic ego system among N dynamic agents whose joint trajectory Y ~ D(x). **Remark 1: "By parameterizing the distribution D(x) by the trajectory x, we model potential interactions between system and agents."** Goal: Prob(c(x_τ, Y_τ) ≥ 0) ≥ 1 − δ for all τ (Problem 1) [FT]. |
| Observation and communication | Delayed observations of the agents. A single online trajectory; no offline calibration data [FT]. No communication [FT: not stated]. |
| Prediction or uncertainty model | Any trajectory predictor (a linear time-delay-embedding predictor in experiments). **Adaptive conformal prediction** (Gibbs & Candès), with a per-horizon quantile δ_t updated online; also a fully adaptive variant with multiple learning rates [FT]. |
| Conflict resolution | MPC with the constraint tightened by ACP regions [FT]. |
| Guarantees and conditions | If the MPC is **recursively feasible**, then (1/T) Σ_t Prob(c(x_{t+1}, Y_{t+1}) ≥ 0) ≥ 1 − δ − p_1, with p_1 → 0 as T → ∞ (eq. 8) [FT]. This is a **time-averaged** guarantee. Theoretical guarantees use only one-step-ahead errors; multi-step regions are heuristic ("not i.i.d. … still serves as a good measure") [FT]. |
| Do others react? | The formulation allows it (Remark 1) [FT]. Experiment: one drone avoiding a thrown frisbee, which does not react [FT]. |
| Stated limitation | MPC feasibility "is worse for our method"; recursive feasibility and backup controllers are future work [FT]. |

---

## 7. When to Switch (Skrynnik et al., TNNLS)

The paper is **abstract only** [AB]; the repository was inspected [RV].

| Field | Finding |
|---|---|
| Problem formulation | Partially observable MAPF. "The agents do not communicate and do not share knowledge on their goals, intended actions, etc." [AB]. |
| Policies | RePlan (heuristic search), EPOM (RL), and three switchers [AB]. In code [RV]: **HSwitcher** uses EPOM if more than 6 agents are visible in the observation (`num_agents_to_switch: 6`); **ASwitcher** uses EPOM when the planner returns no action (`a is None`); **LSwitcher** compares learned value estimates of EPOM and RePlan, with a minimum number of consecutive steps before switching. |
| Treatment of other agents | RePlan feeds visible agents to the planner as **obstacles** (`update_obstacles(obstacles, other_agents)`), with an `ignore_other_agents` option [RV, `planning/replan_algo.py` lines 40–60]. No prediction of others' motion in that code [RV]. |
| Conflict resolution | POMAPF config `collision_system: 'block_both'` (POGEMA environment rule) [RV, `pomapf_env/pomapf_config.py`]. |
| Uncertainty, guarantees | Nothing in the abstract [AB]. No calibrated uncertainty in code [RV]. |
| What it does not address | **Cannot be stated from the paper.** |

---

## 8. MAPF-World (Yang et al., RA-L 2026)

| Field | Finding |
|---|---|
| Problem formulation | Dec-POMDP MAPF on grids; actions {Up, Right, Down, Left, Wait}; vertex and edge collisions; one-shot. Metrics: cooperative success rate (SR), individual success rate (ISR), sum of costs (SoC), runtime [FT]. |
| Observation | 11×11 egocentric observation as 256 tokens: 121 cost-to-go tokens plus 13 nearest agents × 10 tokens. Each agent's tokens are relative position, **relative goal displacement (clamped to the observation boundary)**, last 5 actions, and an inferred action-intention scalar [FT]. |
| Communication | Not described as explicit message passing [FT: not stated]. Neighbour goal displacement and action history are in the observation tokens. How they are obtained physically is not discussed [FT: not stated]. |
| Prediction model | A "slow" world head predicts the next local observation, **including inferred action intentions of the agent and its neighbours**. These are autoregressively fed back for h = 2 steps, then greedy goal-oriented intentions [FT]. Trained by cross-entropy on 80M LaCAM*-derived transitions [FT]. **No calibration or uncertainty quantification** of these predictions [FT: not stated]. |
| Conflict resolution at execution | **Not stated in the paper** (I searched "collision", "shield", "conflict") [FT: not stated]. The benchmark is POGEMA [FT]. The collision system used: [NV]; repository not accessible. |
| Guarantees | None claimed [FT: not stated]. |
| Stated failure analysis | Unfinished agents have lower next-step prediction accuracy (cost-to-go 75% vs 83%; action intention 66% vs 75%). Failures arise in narrow passages, local congestion, and from "limited short-horizon prediction" [FT]. |
| Do others react? | All agents are learned and homogeneous; intentions are predicted, not communicated [FT]. No uncontrolled agents [FT: not stated]. |

---

## Gap 1 additions: conformal prediction with reactive or interacting agents

Directly relevant to "calibrated uncertainty when predicted agents react to the controlled agent".

| Paper | Setting | How reactivity is handled | Guarantee and its conditions | Scope of evaluation |
|---|---|---|---|---|
| **Lekeufack et al., CDT** (ICRA 2024) | Online decision calibration via λ; ego robot near humans | Guarantees hold "for any realization of the data … observations need not be I.I.D. and can even be adversarial" [FT] | Long-run average risk ≤ ε + O(1/t), under "eventually safe" decision families. The authors note the guarantees "share a retrospective flavor … on average over the observed history" [FT] | SDD replay, stock trading, manufacturing [FT] |
| **Binny et al.** (2025) | Ego MPC with CP margins; N other agents also running MPC and reacting | Names it "**endogenous distribution shift**". Iterative CP: recalibrate on rollouts under the current margin, with low-pass filtering of q [FT] | Convergence to a fixed point if L_MPC·L_CP < 1 (Assumptions 1, 3: Lipschitz CP and MPC maps w.r.t. Wasserstein-1). At the fixed point, 1 − ε safety via Lindemann et al. [FT]. Lipschitz constants are not verified for the experiments [FT: not stated] | 2-agent (other agent non-CP) and 3-agent (**all agents use CP**) simulations; K = 250 rollouts per iteration. "If we run ICP for more iterations, the prediction sets start changing again, indicating that the fixed-point for ICP is unstable" (3-agent) [FT] |
| **Mirzaeedodangeh et al.** (L4DC 2026 [MD]) | Single ego among interactive uncontrolled agents, whose y_{t+1} = f_Y(y, x, u, ν) depends on the ego | Episodic: CP under the current policy, then "adversarially robust CP" adjusts the threshold by a policy-to-trajectory sensitivity bound before the update [FT] | **Per-episode** P(safe) ≥ 1 − α. Requires **known Lipschitz constants** L_Yx, L_Yu, etc. of the *unknown* f_Y (Assumption on Lipschitz dynamics). Contraction conditions for convergence [FT] | Car–pedestrian 2D and quadcopter; "safe, episodic **open-loop** planner" [FT] |
| **Cherenson & Panagou, MA-ICP** (2026, arXiv) | Distributed multi-robot missions (payload, formation with obstacles, target tracking) | Mission-level scores allow within-mission dependence. Class-dependent **score-sensitivity bounds** κ handle the shift caused by margin updates. Quantiles are computed by neighbour-to-neighbour communication in finite rounds [FT] | Calibration-conditional coverage per robot class after each update. Conditions: i.i.d. missions given history (Assumption 2), a score-sensitivity bound (Assumption 3), an initial conservative margin (Assumption 4), a fixed subteam [FT] | Episodic, mission-by-mission calibration. Future work: data reuse and anytime-valid guarantees [FT] |
| **Huang et al., ICP** (2025) | Robot MPC in crowds | Iteratively simulates humans **conditioned on the planned robot motion**, then calibrates CP on that decision-dependent data [FT] | Distribution-free guarantee relative to the **human simulator's** distribution [FT for method; I for what it implies] | Crowd simulation [FT] |
| **Wang et al.** (2026) | Neural MPC; uncontrollable agent whose behaviour depends on system state | "Region-wise robust CP" for policy-induced shift; two-loop SCP [FT] | Theory for a single uncontrollable agent; multi-agent only in experiments [FT] | Interactive pedestrians [FT] |
| **Dixit et al.** (2023) | See §6 | D(x) may depend on the ego (Remark 1) [FT] | Time-averaged; recursive feasibility assumed [FT] | Frisbee [FT] |
| **Huriot & Sibai** (2025) | See §3 | Any-sequence CDT bound [FT] | Average-loss, not collision. Bounded error and feasibility assumed [FT] | Recorded pedestrians [FT] |
| Kuipers et al. MA-COPP (CDC 2024) | Joint prediction regions when ego agents change policy | Density-ratio reweighting [AB] | Marginal coverage [AB] | PettingZoo, F1TENTH [AB] |
| **Strawn et al. CP-Solver** (Stage 1) | **Grid MAPF**, centralized ECBS; uncontrollable agents | Uncontrollable agents are not influenced by controlled ones (Stage 1 [FT]) | One-shot statistical guarantee | Warehouse and game maps |

**Search result.** No paper found that applies interactive or reactive-agent CP to **discrete, decentralized, grid MAPF** with many homogeneous learned agents. Searches are recorded in `data/search_log.md`. This is search-limited absence evidence only [I].

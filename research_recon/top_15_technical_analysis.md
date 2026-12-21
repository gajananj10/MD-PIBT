# Technical analysis of the 15 most relevant papers

## How to read this file

**Claim classes.** Every paper-level claim carries one class tag (definitions in [README.md](README.md#claim-classification)):

| Tag | Class | Meaning |
|---|---|---|
| **FT** | Full-text verified | Read in the full paper. The copy inspected is named under each paper. |
| **AB** | Abstract verified | Read only in the abstract. |
| **MD** | Metadata only | Bibliographic record only (Crossref or OJS metadata). |
| **RV** | Repository verified | Read in source code at the commit in `data/repositories_inspected.csv`. Code was **not executed**. |
| **NV** | Not verified | Searched for but not found in the text I extracted. This does **not** mean the paper lacks it. |
| **[I]** | Interpretation | My interpretation. Not a claim made by the authors. |

**Method.**
- Full texts were downloaded from arXiv, jair.org, ojs.aaai.org, NSF PAR and an author's website.
- Text was extracted with `pdftotext`.
- Each paper was read through four routes: abstract and introduction, conclusion and limitations sections, appendices where they are
  referenced, and keyword-targeted sentence extraction (assumptions, guarantees, communication, observation, baselines, metrics,
  limitations).
- This is **not a line-by-line reading of every page**. Figures and tables were read only where their captions or text were extracted.
- A field marked **NV** means the targeted search did not surface the information. It may still be in the paper.

**Quotations.** Quoted text was copied from the extracted PDF text. Hyphenation and ligatures were normalised.

**Limitations.** The "Explicitly reported limitations" row lists **only** what the authors state: limitation sections, future-work
statements, or explicit "does not" sentences. Where a paper has no limitations section, this is said.

**Selection of the 15.** The aim was coverage of the eight interest areas, not citation ranking. The selection is a judgement [I].

| # | Paper | Main reason for selection |
|---|---|---|
| 1 | PRIMAL2 | Decentralized lifelong learned MAPF; hand-crafted intention forecast |
| 2 | DCC | Learned selective communication |
| 3 | Follower | Communication-free decentralized lifelong MAPF |
| 4 | MATS-LP | Decentralized look-ahead search with intention simulation |
| 5 | MAPF-GPT | Large-scale imitation learning, decentralized execution |
| 6 | Atzmon et al. 2020 | k-robust plans, robust execution, delayed communication |
| 7 | Shahar et al. 2021 | Time uncertainty, safety guarantees, sensing/communication replanning |
| 8 | Hönig et al. 2019 | Action Dependency Graph for robust and persistent execution |
| 9 | RMADER | Decentralized planning with communication delay |
| 10 | DREAM | Decentralized planning with interactive dynamic obstacles and message drops |
| 11 | Zhu et al. 2021 | Communication-free learned trajectory prediction plus MPC |
| 12 | Strawn et al. 2025 (CP-Solver) | Conformal prediction inside a MAPF solver |
| 13 | Lindemann et al. 2023 | Conformal prediction for planning (single agent) |
| 14 | Chiva Gil et al. 2025 | Predictability as a coordination signal, no communication |
| 15 | Grover et al. 2023 | Deadlock theory and resolution for reactive multi-robot control |

---

## 1. PRIMAL2: Pathfinding via Reinforcement and Imitation Multi-Agent Learning – Lifelong

- **Bibliography (Crossref-verified):** M. Damani, Z. Luo, E. Wenzel, G. Sartoretti. *IEEE Robotics and Automation Letters*, 2021.
  DOI 10.1109/LRA.2021.3062803. arXiv 2010.08184.
- **Copy inspected:** arXiv v3 (4 Mar 2021), headed "IEEE RA-L preprint version, received October 2020".
- **Repository:** marmotlab/PRIMAL2 (RV, medium depth).

| Field | Content | Class |
|---|---|---|
| Problem | Lifelong MAPF (a new goal on arrival), plus one-shot MAPF, in dense, highly structured maze-like worlds. | FT |
| Environment | 4-connected grid. Structured worlds from a maze generator parameterised by size, obstacle density and corridor length. | FT |
| Architecture | Fully decentralized execution of a learned policy. Distributed RL combined with IL training. | FT |
| Observation | 11×11 field of view. Binary maps of obstacles, other agents, observed agents' goals and own goal. Goal unit vector and distance. Path-length map. 3 "A* maps" of nearby agents' predicted next positions. Corridor maps (ΔX, ΔY, blocking). | FT |
| Communication | "without any explicit communication". The A* maps "would only require agents locally share goal information with their neighbors". | FT |
| Prediction | Single-agent A* forecast of neighbours' next 3 positions, "under the assumption that each agent is alone in the world". | FT |
| Planning | Reactive policy, no search at run time. IL expert is ODrM* (ε = 2). | FT |
| Conflict resolution | Learned conventions (corridor rules). Invalid actions (into an obstacle or agent) are prevented during training. The paper says collisions remain possible, "such as two agents trying to move into the same empty cell". | FT |
| Safety guarantee | None claimed. The paper describes PRIMAL2 as "decentralized and incomplete". | FT |
| Deadlock | Corridor conventions and the blocking map are designed to avoid corridor deadlocks. No recovery mechanism or guarantee. | FT |
| Dynamic obstacles | None; only other agents. | FT ([I] absent from the experiments described) |
| Experiments | Teams of 4–1024 agents (scaling to 2048 stated), worlds {20, 40, 80, 160}, density {0.3, 0.65}, corridor length {1, 10, 20}. About 10 h of training on one workstation. | FT |
| Baselines and metrics | One-shot: CBSH-RCT, ODrM* (ε = 10), 60 s timeout; metrics makespan and success rate. LMAPF: throughput. The LMAPF baselines were not extracted (NV). | FT |
| Explicit limitations | Paths "tend to be considerably longer than ODrM* and CBSH-RCT on average", attributed to its "decentralized and incomplete nature". Future work: recurrent architectures, RL/IL ratios, off-policy learning. No limitations section. | FT |
| Code vs paper | The code sums the forecasts of all agents and then crops to the field of view. The paper speaks of "nearby agents". See `repository_analysis.md` §8. | RV + [I] |

## 2. Learning Selective Communication for Multi-Agent Path Finding (DCC)

- **Bibliography (Crossref-verified):** Z. Ma, Y. Luo, J. Pan. *IEEE RA-L*. DOI 10.1109/LRA.2021.3139145. Crossref issued year 2022;
  arXiv 2109.05413 (v1 2021).
- **Copy inspected:** arXiv v2 (23 Dec 2021).
- **Repository:** ZiyuanMa/DCC (RV, deep).

| Field | Content | Class |
|---|---|---|
| Problem | Classical one-shot MAPF: vertex and swapping conflicts, stay at target, sum of costs. | FT |
| Architecture | Decentralized execution of a learned policy. Distributed RL training (from DHC) with a curriculum. | FT |
| Observation | 9×9 field of view, 6 channels including 4 DHC heuristic channels for the agent's own goal. | FT |
| Communication | Request–reply. Neighbour j is "relevant and influential" if its presence changes agent i's temporary decision. The decision is learned from local observation. | FT |
| Communication imperfections | Delay, loss and bandwidth limits were not found in the text (NV). The code models communication as instantaneous and lossless (RV). | NV / RV |
| Prediction | None explicit. | FT ([I]) |
| Conflict resolution | Learned. In the code, the environment cancels swaps and resolves vertex conflicts (RV). | RV |
| Safety guarantee | None claimed. | FT (none found) |
| Deadlock | Not addressed explicitly. | NV |
| Experiments | 40×40 and 80×80 maps, density 0.3. Agents {4, 8, 16, 32, 64}, plus 128 on 80×80. 200 instances per setting. Step limits 256 and 386. | FT |
| Baselines and metrics | PRIMAL, DHC, and a request–reply baseline with a predefined scope. Metrics: success rate, average steps, communication frequency. | FT |
| Explicit limitations | "There is an additional computational cost associated with selecting neighboring agents. In extreme cases … O(n×p)". Future work: centralized training frameworks, excluding sets of neighbours, the maximum number of agents DCC can handle. | FT |

## 3. Learn to Follow: Decentralized Lifelong Multi-Agent Pathfinding via Planning and Learning (Follower)

- **Bibliography (Crossref- and OJS-verified):** A. Skrynnik, A. Andreychuk, M. Nesterova, K. Yakovlev, A. Panov. *Proc. AAAI* 38(16),
  pp. 17541–17549, 2024. DOI 10.1609/aaai.v38i16.29704. arXiv 2310.01207.
- **Copy inspected:** official AAAI PDF from ojs.aaai.org; arXiv v1 also read.
- **Repository:** Cognitive-AI-Systems/learn-to-follow (RV, deep).

| Field | Content | Class |
|---|---|---|
| Problem | Decentralized lifelong MAPF, framed as a partially observable multi-agent MDP. | FT |
| Environment | 4-connected grid. The agent knows the static map and observes other agents in an m×m window. | FT |
| Architecture | Decentralized: per-agent heuristic search plus a learned RL follower. | FT |
| Observation | Local m×m window. Agents' locations only: "When observing them, no communication occurs". | FT |
| Communication | Assumes "agents cannot reliably communicate with each other or a central unit". | FT |
| Prediction | None. The dynamic cost counts past observations of agents per cell (Eq. 4). This is a history heat map, not a forecast. | FT + RV + [I] |
| Planning | A* with a static topology cost plus the dynamic observation-count cost, "penalizing the paths that are likely to cause deadlocks". | FT; RV matches |
| Conflict resolution | The learned follower handles "short-term conflict resolution". In experiments: "the environmental conflict-handling mechanism from PRIMAL2 – when two or more agents decide to move to the same cell, only one of them succeeds while the rest stay put." | FT |
| Safety guarantee | None claimed. Collision avoidance in the evaluation is provided by the environment. | FT + [I] |
| Deadlock | Congestion-avoiding cost. No recovery mechanism or guarantee. | FT |
| Dynamic obstacles | None. | FT ([I]) |
| Experiments | 65×65 maze maps (PRIMAL2), 20×20 random maps (PICO/SCRIMP), den520d and Paris_1 downscaled to 64×64, the RHCR warehouse map. Episodes of 512 steps (up to 10,000 tested). 10 instances per agent count. | FT |
| Baselines and metrics | PRIMAL2, SCRIMP, PICO (excluded from later evaluations), PIBT, RHCR (tuned horizon 20, replanning rate 5, time-capped). Metrics: throughput and runtime. | FT |
| Explicit limitations | Future work: "enriching the action space of the agents, handling uncertain observations and external stochastic events". No limitations section. | FT |
| Code vs paper | Experiment configs use POGEMA `collision_system: soft`. Whether this equals the paper's "only one of them succeeds" rule was **not verified**. | RV + NV |

## 4. Decentralized Monte Carlo Tree Search for Partially Observable Multi-Agent Pathfinding (MATS-LP)

- **Bibliography (Crossref-verified):** A. Skrynnik, A. Andreychuk, K. Yakovlev, A. Panov. *Proc. AAAI* 38(16), 2024.
  DOI 10.1609/aaai.v38i16.29703. arXiv 2312.15908.
- **Copy inspected:** arXiv v1 ("pre-print version of the paper accepted to AAAI 2024"). The official OJS PDF was not inspected.
- **Repository:** Cognitive-AI-Systems/mats-lp (RV, deep).

| Field | Content | Class |
|---|---|---|
| Problem | Decentralized lifelong MAPF with local observation and restricted communication. | FT |
| Stated assumptions | "We assume that the outcomes of the actions are deterministic and no inaccuracies occur when executing the actions." "We assume that each agent is aware of the global goals of other agents visible to them at the current moment." | FT |
| Architecture | Per-agent neural MCTS over an intrinsic MDP. | FT; RV matches |
| Observation | 11×11 field of view; global static map; visible agents and their current targets. | FT |
| Communication | "does not require explicit agent communication". It does rely on knowing the visible agents' goals (above). | FT |
| Prediction | Neighbours are simulated inside the tree using the learned CostTracer policy. Joint actions are enumerated for "the closest 3 agents, including the main agent". | FT; RV: other neighbours fixed to the policy argmax |
| Planning | AlphaZero-style MCTS, 250 expansions per iteration, c = 4.4, γ = 0.96. | FT |
| Conflict resolution | Implicit, through joint look-ahead. In the code, the environment uses POGEMA `soft` (RV). | FT / RV |
| Safety guarantee | None claimed. | FT (none found) |
| Deadlock | Not addressed explicitly. | NV |
| Dynamic obstacles | None. | [I] |
| Experiments | 40 random maps; mazes 10×10, 20×20 and 30×30 (50 each); a further map type not extracted (NV). | FT |
| Baselines and metrics | SCRIMP, PRIMAL2 and others. Metric: throughput. Paper-stated: +15.6% throughput over SCRIMP on random maps, on average. | FT |
| Explicit limitations | Future work: a fully learnable MCTS (learn the simulation policy). No limitations section. | FT |

## 5. MAPF-GPT: Imitation Learning for Multi-Agent Pathfinding at Scale

- **Bibliography (Crossref-verified):** A. Andreychuk, K. Yakovlev, A. Panov, A. Skrynnik. *Proc. AAAI* 39(22), 2025.
  DOI 10.1609/aaai.v39i22.34477. arXiv 2409.00134.
- **Copy inspected:** arXiv v5 (8 Apr 2025), with appendices.
- **Repository:** CognitiveAISystems/MAPF-GPT (RV, medium).

| Field | Content | Class |
|---|---|---|
| Problem | One-shot MAPF as sequential decision-making with decentralized policies. A lifelong variant is also trained. | FT |
| Architecture | Decentralized execution of one shared transformer policy, trained by imitation learning only. Models of 2M, 6M and 85M parameters. | FT |
| Observation | 256 tokens: 121 cost-to-go tokens for the 11×11 field of view, plus 135 tokens for up to 13 agents in view. Each agent gets "2 for the current position, 2 for goal location, 5 for action history, and 1 for the next greedy action". | FT; RV matches |
| Communication | "without additional heuristics or communication". Neighbours' goals and recent actions are, however, part of the observation. | FT + [I] |
| Prediction | Implicit. The greedy action is the move that reduces each agent's own cost-to-go. | FT |
| Training data | About 1 billion observation–action pairs from LaCAM solutions on POGEMA-generated maps. RHCR is the expert for lifelong. | FT |
| Conflict resolution | Learned. Execution-time conflict handling is that of the POGEMA environment (RV, `soft` in the example script). | RV |
| Safety guarantee | Appendix E: "lacks theoretical guarantees". | FT |
| Deadlock | Not addressed explicitly. | NV |
| Experiments | Random, Mazes, Warehouse, Cities-tiles and Puzzles maps (Puzzles: 2–4 agents). | FT |
| Baselines and metrics | DCC and SCRIMP (pre-trained weights), with LaCAM as reference. Metrics: success rate, SoC relative to LaCAM, runtime. | FT |
| Explicit limitations | Appendix E: lacks theoretical guarantees; training large models is expensive; "sensitive to the quality of trajectories in the expert data set"; unclear how well other experts (e.g. CBS) can be replicated. A footnote says earlier versions, including the AAAI'25 version, report different SCRIMP results "due to a technical error". | FT |

## 6. Robust Multi-Agent Path Finding and Executing

- **Bibliography (Crossref- and OJS-verified):** D. Atzmon, R. Stern, A. Felner, G. Wagner, R. Barták, N.-F. Zhou. *Journal of AI
  Research* 67, pp. 549–579, 2020. DOI 10.1613/jair.1.11734.
- **Copy inspected:** official JAIR PDF (jair.org).
- **Repository:** none identified (NV).

| Field | Content | Class |
|---|---|---|
| Problem | MAPF robust to unexpected delays. A k-robust plan stays safe if each agent is delayed up to k times. Robust execution policies handle more delays than that. | FT |
| Architecture | Centralized offline planning (A*-based, CBS-based kR-CBS, Picat constraint programming) plus online execution policies. | FT |
| Observation | Not a partial-observability setting [I]. | [I] |
| Communication | Execution policies are also given for imperfect communication or synchronization ("agents can only communicate every few time steps"). The paper relates communication delay to the required k. | FT |
| Prediction | None. | [I] |
| Conflict resolution | Plan-time conflict constraints extended to k-delay conflicts. Execution-time repair or replanning. | FT |
| Safety guarantee | Necessary and sufficient conditions for k-robustness. Execution policies are proved robust: "the agents do not collide with each other even if unexpected delays occur". | FT |
| Deadlock | Not addressed as a separate topic. | NV |
| Experiments | Paper-stated: k-robust plans with a "minimal increase in plan cost". Picat is better on small domains, CBS-based on large ones, up to 100 agents. k > 0 reduces re-plans. Map details were not extracted (NV). | FT |
| Explicit limitations / future work | ICTS-based solvers; the makespan objective; "non-uniform communication frequency"; per-agent or pairwise k; weighted actions. | FT |

## 7. Safe Multi-Agent Pathfinding with Time Uncertainty

- **Bibliography (Crossref-verified):** T. Shahar, S. Shekhar, D. Atzmon, A. Saffidine, B. Juba, R. Stern. *JAIR* 70, pp. 923–954, 2021.
  DOI 10.1613/jair.1.12397.
- **Copies inspected:** official JAIR PDF and the NSF PAR copy (same header).

| Field | Content | Class |
|---|---|---|
| Problem | MAPF-TU: each edge has lower and upper bounds on traversal time. A safe solution is "guaranteed to avoid collisions". | FT |
| Architecture | Centralized offline solvers A*+OD_TU and CBS_TU, plus online replanning. | FT |
| Observation / communication | Two online settings: (a) agents sense current time and location; (b) agents "can also communicate seamlessly during execution". | FT |
| Safety and optimality | Both solvers are "sound and complete" and optimal. Replanning preserves safety. | FT |
| Results | Replanning reduces execution cost, by up to "a factor of 1.5" with communication (paper-stated). | FT |
| Explicit limitations | The bounds are an input assumption (Sec. 9.2 proposes learning them). The replanning approach is not complete: the Fig. 8 instance has no safe offline solution but has a sensing-policy solution. Offline policy generation is left to future work (cf. Dec-POMDP). | FT |

## 8. Persistent and Robust Execution of MAPF Schedules in Warehouses

- **Bibliography:** W. Hönig, S. Kiesel, A. Tinka, J. W. Durham, N. Ayanian. *IEEE RA-L*. Crossref DOI **10.1109/LRA.2019.2894217**,
  issued 2019-04. This DOI was accepted after **manual review**: title similarity 1.0, but the automatic author check failed on the
  diacritic (Crossref "Honig" vs "Hönig").
- **Copy inspected:** author-hosted PDF (whoenig.github.io), headed "IEEE RA-L preprint, accepted December 2018".

| Field | Content | Class |
|---|---|---|
| Problem | Executing MAPF plans persistently (lifelong) and robustly on robots with higher-order dynamics in a warehouse. | FT |
| Architecture | Centralized planner (ECBS-TA in experiments). Execution follows the Action Dependency Graph (ADG), which has intra-robot (Type 1) and inter-robot precedence (Type 2) edges, built in O(R²T²). Re-planning overlaps execution via commit cuts. | FT |
| Communication | Robots "only need to communicate when an action is finished". The paper compares this with MAPF-POST's continuous broadcasting. | FT |
| Safety and liveness | Claims "stronger guarantees on collision-free operation (robots can have arbitrary dynamic limits)". Completeness and liveness rely on the well-formed infrastructure assumption. Plans that need synchronous execution (e.g. 4-robot rotation in a 2×2 grid) appear as ADG cycles and can be prevented by an extra edge conflict. | FT |
| Dynamic obstacles | Robustness tested with "unknown, time-varying dynamic limits as well as a randomly appearing obstacle". | FT |
| Experiments | HARMONIES "small 1" scenario (50 robots, 600 shelves, 8 stations); ECBS-TA, w = 2; mixed-reality experiment with differential-drive robots. Paper-stated: re-planning takes 15 s on average, no unnecessary wait time, u(500) = 0.24, zero reported collisions. | FT |
| Explicit limitations | No limitations section. Assumptions as listed above. | FT |

## 9. Robust MADER: Decentralized Multiagent Trajectory Planner Robust to Communication Delay in Dynamic Environments

- **Bibliography (Crossref-verified):** K. Kondo, R. Figueroa, J. Rached, J. Tordesillas, P. C. Lusk, J. P. How. *IEEE RA-L*, 2024.
  DOI 10.1109/LRA.2023.3342561. arXiv 2303.06222.
- **Copy inspected:** arXiv v6, headed "IEEE RA-L preprint, accepted November 2023".
- **Repository:** mit-acl/rmader (RV, medium).

| Field | Content | Class |
|---|---|---|
| Problem | Decentralized, asynchronous multi-UAV trajectory planning in continuous 3D with dynamic obstacles and communication delay. | FT |
| Communication | Requires trajectory sharing. Delay Check, two-step publication, and trajectory storing and checking. | FT; RV matches (`rmader_ros.cpp:583–660`) |
| Safety guarantee | Proof of recursive feasibility (collision-free across replanning) "within the bound of maximum communication delays" (Prop. 1). | FT |
| Explicit limitations | "RMADER requires a bound on the maximum communication delay to ensure safety and does not handle complete communication drops." A larger delay check increases rejections, "leading to more conservative results". | FT |
| Dynamic obstacles | Simulation: obstacles on "randomized trefoil trajectories". How agents obtain obstacle trajectories was not found in the paper (NV). In the code, simulated obstacles publish exact analytic trajectories (RV). | FT / NV / RV |
| Experiments | 100 runs of 10-agent position exchange with introduced delays up to 300 ms. 100 runs with 10 agents and 10 obstacles at 50 ms delay. Hardware: 6 UAVs and 2 dynamic obstacles over mesh WiFi (49.8 ms average, 483 ms maximum delay). | FT |
| Baselines and metrics | MADER, EGO-Swarm, EDG-Team, RMADER without check. Metrics: collision-free rate, number of stops, travel distance and time. Paper-stated: 100% collision-free vs 83% for the next-best asynchronous decentralized method. | FT |
| Contrasting prior work cited | AsyncBVC "can guarantee safety even with communication delays and drops" and does not need the delay bound (as described by RMADER's authors; AsyncBVC itself was not read). | FT (second-hand) |

## 10. DREAM: Decentralized Real-time Asynchronous Probabilistic Trajectory Planning for Collision-free Multi-Robot Navigation in Cluttered Environments

- **Bibliography (Crossref-verified):** B. Şenbaşlar, G. S. Sukhatme. *IEEE Transactions on Robotics*. DOI 10.1109/TRO.2024.3509015,
  Crossref issued year 2025. The first-author name is garbled in Crossref ("Baskn"). arXiv 2307.15887.
- **Copy inspected:** arXiv v2 (20 May 2024).

| Field | Content | Class |
|---|---|---|
| Problem | Decentralized real-time navigation among static obstacles, **interactive** dynamic obstacles and teammates. | FT |
| Observation | Onboard sensing classifies static obstacles, dynamic obstacles and teammates. Teammates need "geometry-only sensing". | FT |
| Communication | Handles asynchronous planning and "message delays, drops, and re-orderings" (abstract), via discretized separating hyperplane trajectories (DSHTs). | FT |
| Prediction | Dynamic obstacles have movement and interaction models (vector fields), with probabilities from three online model-based predictors. These models do not capture interactions among dynamic obstacles or with multiple teammates. | FT |
| Planning | Multi-objective discrete search that minimizes collision probabilities and DSHT violations, then QP trajectory fitting. | FT |
| Safety guarantee | Probabilistic minimization. A deterministic guarantee was not found (NV). The paper notes "violating a separating hyperplane does not necessarily result in a collision". | FT / NV |
| Deadlock | Claims better deadlock resolution than short-horizon methods because of a longer horizon. No guarantee found. | FT |
| Experiments | 25,400 random simulation cases; 2,100 cases against three baselines (identities NV); real quadrotors. Paper-stated: up to 1.68× success at 0.28× time (single robot) and 2.15× success at 0.36× time (multi-robot) vs the best baseline. | FT |
| Explicit limitations / future work | Modelling interactions among dynamic obstacles. | FT |

## 11. Learning Interaction-Aware Trajectory Predictions for Decentralized Multi-Robot Motion Planning in Dynamic Environments

- **Bibliography (Crossref-verified):** H. Zhu, F. Martinez Claramunt, B. Brito, J. Alonso-Mora. *IEEE RA-L*, 2021.
  DOI 10.1109/LRA.2021.3061073. arXiv 2102.05382.
- **Copy inspected:** arXiv v2.

| Field | Content | Class |
|---|---|---|
| Problem | Decentralized multi-robot (quadrotor) MPC in dynamic environments without communication. | FT |
| Assumptions | "each robot can observe the states (positions and velocities) of all other robots and moving obstacles and keep their history information". Moving obstacles follow a constant-velocity model over the horizon. | FT |
| Prediction | RNN interaction-aware predictor of neighbour trajectories, trained on demonstrations from a centralized sequential MPC that uses communication. | FT |
| Safety guarantee | None formal. Safety is evaluated by counting colliding runs (out of 50). | FT |
| Experiments | Six quadrotors in four scenarios, including (a)symmetric swaps. Real flights with 3 quadrotors among walking humans. | FT |
| Baselines and metrics | Constant-velocity-prediction MPC, centralized sequential MPC, BVC. Metrics: collisions, trajectory length and duration, speed. | FT |
| Explicit limitations / future work | "take into account sensing uncertainties and consider more complex unstructured environments with static obstacles". | FT |

## 12. Multi-Agent Path Finding Among Dynamic Uncontrollable Agents with Statistical Safety Guarantees (CP-Solver)

- **Bibliography:** K. J. Strawn, T. Phan, E. Wang, N. Ayanian, S. Koenig, L. Lindemann. arXiv 2507.22282 (29 Jul 2025).
- **Status: preprint.** Crossref did not return a matching record, so the venue is **not verified**.
- **Copy inspected:** arXiv v1.

| Field | Content | Class |
|---|---|---|
| Problem | MAPF among dynamic uncontrollable agents (DUA), one-shot (open-loop) and lifelong (closed-loop, receding horizon). | FT |
| Architecture | **Centralized** ECBS variant for the controlled agents. | FT |
| Prediction | Any learned predictor (e.g. LSTM) for uncontrollable agents, plus conformal prediction regions (normalised, LCP-style). The regions are discretized into vertex sets that ECBS avoids. | FT |
| Safety guarantee | If controlled agents avoid the CP vertex sets, collisions with uncontrollable agents are avoided with probability ≥ 1−δ. "Statistical guarantees on collision-free paths for one-shot missions". | FT |
| Assumptions | Data drawn independently from the trajectory distribution; that distribution is independent of the controlled agents. "In our experiments, the dynamic uncontrollable agents are given the right of way and are not influenced by controlled agents." | FT |
| Experiments | 3 warehouse maps; game maps den201d and arena. 5–50 controlled and 1–40 uncontrolled agents; δ ∈ {0.01, 0.05}; conflict horizon and replanning window 1–15; 3 random initialisations per configuration. | FT |
| Baselines and metrics | IGNORE-ECBS, OBSTACLE-ECBS (current positions as static obstacles), PRED-ECBS (predictions without CP). Metrics: throughput, collisions, runtime. | FT |
| Explicit limitations | RHCR-style algorithms "are in general incomplete". Lifelong well-formedness "may not hold". Future work: robustness to distribution shift and better prediction accuracy. | FT |

## 13. Safe Planning in Dynamic Environments Using Conformal Prediction

- **Bibliography (Crossref-verified):** L. Lindemann, M. Cleaveland, G. Shim, G. J. Pappas. *IEEE RA-L*, 2023. DOI 10.1109/LRA.2023.3292071.
  arXiv 2210.10254.
- **Copy inspected:** arXiv v2 (8 Jun 2023).

| Field | Content | Class |
|---|---|---|
| Problem | **Single** controlled system: MPC among uncontrolled dynamic agents (pedestrians) with probabilistic safety. Not multi-robot coordination [I]. | FT + [I] |
| Prediction | Trajectory predictor (social LSTM in the experiments) with conformal prediction regions, giving probabilistic guarantees with no distributional assumption on the predictor. | FT |
| Assumptions | Assumption 1: the trajectory distribution is independent of the controlled system (it "approximately holds" for conservative driving). Assumption 2: offline trajectory data is available. | FT |
| Safety guarantee | Safety holds with a user-defined probability (open-loop Theorem 2; a closed-loop variant is also given). | FT |
| Explicit limitations | Non-interactive methods can freeze or deadlock "due to too large prediction uncertainty". Higher confidence gives more conservative plans. Union bounding over time steps (Theorem 1) induces conservatism. Future work: handle "an arbitrary number of agents", and compare predictors. | FT |
| Experiments | Mobile-robot example; CARLA pedestrian-filled intersection. | FT |

## 14. Predictability Awareness for Efficient and Robust Multi-Agent Coordination

- **Bibliography:** R. Chiva Gil, D. Jarne Ornia, K. A. Mustafa, J. Alonso-Mora. AAMAS 2025 (Crossref proceedings-article, DOI
  **10.65109/hhpp1298**). The DOI prefix is unusual; **manual check recommended**. arXiv 2411.06223.
- **Copy inspected:** arXiv v2 (10 Jun 2025). The official AAMAS PDF download did not complete.

| Field | Content | Class |
|---|---|---|
| Problem | Continuous multi-agent navigation with sequential predict-and-plan MPC. | FT |
| Method | Adds predictability as an objective: free energy, reduced (under bounds) to the KL divergence between an agent's own plan and an external prediction of itself. Chance-constrained collision avoidance. | FT |
| Communication | "without the need of explicit high level control or communication". | FT |
| Stated assumption | "The method assumes that agents can approximate each other's expectations, often implying a shared prediction model." | FT |
| Safety guarantee | Chance constraint: collision probability below ε_k given the prediction model. No deterministic guarantee found (NV). | FT / NV |
| Experiments | Multi-robot problems; autonomous driving with human-driver data from the Waymo Open Motion Dataset (benefit "even when only the ego-agent uses this strategy"). Numeric details NV. | FT |
| Explicit limitations | The shared-model assumption (above). The future-work text was cut off in extraction (NV). | FT / NV |

## 15. The Before, During, and After of Multi-robot Deadlock

- **Bibliography (Crossref-verified):** J. Grover, C. Liu, K. Sycara. *International Journal of Robotics Research*.
  DOI 10.1177/02783649221074718.
  - Crossref issued year: **2022** (online).
  - Volume and issue 42(6), 2023, come from a web snippet only. **Not verified.**
- **Copy inspected:** arXiv 2206.01781 v1 (IJRR template).

| Field | Content | Class |
|---|---|---|
| Problem | Deadlock in multi-robot control using control-barrier-function QPs (continuous, reactive). | FT |
| Results | Symmetric initial and goal configurations lead to deadlock; heterogeneous controller parameters "may not be enough". Deadlock is a force equilibrium on the safe-set boundary; the deadlock set is non-empty and bounded. The number of deadlock configurations grows "approximately exponentially with the number of robots", making N ≥ 4 complex. | FT |
| Deadlock recovery | A "provably-correct decentralized algorithm for deadlock resolution". Demonstrated with 2 and 3 robots in simulation and on Khepera-IV hardware. | FT |
| Position on perturbations | Perturbations "lack formal guarantees". "A guaranteed way to resolve deadlock is to allow it to occur and then correct it using a reactive mechanism." | FT |
| Explicit limitations / future work | Extend to N ≥ 4; analyse other reactive controllers (velocity obstacles, safe-set methods). | FT |

---

## Cross-paper synthesis (interpretation, [I])

The following patterns rest on the FT rows above.

1. **Three communities, three notions of "safe".**
   - **Discrete robust-execution papers (6, 7, 8)** give deterministic guarantees. They rely on centralized planning and on bounded
     disturbances (k delays, time bounds) or on precedence enforcement (ADG).
   - **Continuous decentralized planners (9, 10)** give guarantees conditional on communication assumptions (RMADER: a known delay bound)
     or minimise collision probability (DREAM).
   - **Learned grid-MAPF methods (1–5)** claim no guarantees. Collision handling is delegated to the simulator (explicit in Follower's paper).
2. **Neighbour intent is often given rather than inferred.** MATS-LP (explicit assumption), MAPF-GPT (goal tokens) and PRIMAL2 (A* maps from
   goals) all use other agents' goals. Zhu et al. assume full state observation of all robots. Prediction **under unknown goals with local
   sensing** appears less studied *within grid MAPF*. This is a tentative reading; see the gaps document for counter-evidence.
3. **Conformal prediction has entered MAPF only centrally.** Paper 12 is a centralized ECBS. Paper 13 is single-agent and explicitly lists
   multi-agent handling as future work. Both assume the uncontrolled agents are not influenced by the controlled ones.
4. **Communication imperfection is treated mainly in continuous planners and in classical robust execution.**
   - RMADER: bounded delay, no drops.
   - DREAM: delays and drops.
   - Atzmon: periodic communication.
   - Learned MAPF communication (DCC) assumes ideal channels (RV).
5. **Deadlock theory (15) is continuous-domain.** The grid learned methods handle congestion heuristically (Follower's cost, PRIMAL2's
   conventions) without recovery guarantees.

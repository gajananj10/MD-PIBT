# Counter-evidence searches for the candidate gaps (Task 5, step 4)

- **Date and tool:** 2026-12-21, Consensus `search`, free plan.
- **Searches:** four, each with `page_size = 20` and no filters.
- **What the records contain:** title, first author et al., year, venue, an abstract and a Consensus link. They contain **no DOIs**.
- **Claim class:** every entry below is **Abstract verified** at best. Bibliographic details are **Metadata only** (Consensus record, not
  checked in Crossref).
- **Not yet merged:** none of these new hits has been added to `paper_catalogue.csv`. They are recorded here as evidence that bears on the
  gap assessment.

Each search below lists, for each relevant hit, the title, the year and venue from the Consensus record, and what the abstract states that
bears on the gap.

## S1. "decentralized multi-agent path finding predicting other agents' intentions with unknown goals under partial observability"

| Hit | Year / venue (record) | Bearing on gap 1 (decentralized prediction under partial observability) |
|---|---|---|
| When to Switch: Planning and Learning for Partially Observable MAPF (Skrynnik et al.) | 2023, IEEE TNNLS (Crossref: 2024, DOI 10.1109/tnnls.2023.3303502) | Abstract: "we assume that the agents do not communicate and do not share knowledge on their goals, intended actions". **Contradicts** "all grid learners use neighbour goals". The setting exists; explicit prediction is not described in the abstract. |
| Decentralized Master-Mind (Vyaltsev et al.) | 2026, arXiv | Iterative refinement of action *intents* through communication rounds. Intent is exchanged, not inferred. |
| MAPF-World (Yang et al.) | 2026, IEEE RA-L | Predicts the next local observation and "neighboring agents' action intentions". |
| VIPER: Virtual Intent and Predictive Execution in MARL (Du et al.) | 2026, ISAS | Infers others' goals using pre-trained value functions. Continuous MARL navigation, not grid MAPF. |
| Computing Universal Plans for Partially Observable Multi-Agent Routing Using ASP (Zhu et al.) | 2026, EPTCS | Observation-to-action policies for partially observable agents, with no collisions. |
| Optimizing pathfinding for goal legibility and recognition (Bernardini et al.) | 2024, Artificial Intelligence | Goal recognition by an external observer (the reverse direction: legibility). |
| Decentralized non-communicating multiagent collision avoidance with deep RL (Chen et al.) | 2017, ICRA | Continuous; "intent (e.g. goal) is unobservable to the others". |
| Strengthening Cooperation via Addressing Persistent Blocking in PO-MAPF (APB; Li et al.) | 2026, SSRN (preprint) | Deadlock-pattern-specific resolution (relevant to gap 6). |

## S2. "learning-based multi-agent path finding robustness to communication delay or packet loss"

| Hit | Year / venue (record) | Bearing on gap 4 (communication failures and delays) |
|---|---|---|
| DHC-R: Evaluating DHC and Improving Robustness for Learnable Decentralized PO-MAPF (Savinov et al.) | 2023, LNCS | Abstract: DHC "deteriorates when agents encounter complete packet loss". DHC-R adds randomness to the communication block during training. **Directly contradicts** "communication failures have not been studied for learned decentralized MAPF". |
| HiRiSC (Shen et al.) | 2026, Measurement Science and Technology | Reports stable performance "under bandwidth limits, packet loss up to 20%". Uses an execution cascade with a shield and PIBT-style arbitration. |
| Hybrid Centralized Distributed Control for Lifelong MAPF over Wireless Connections (Cao et al.) | 2026, arXiv | Unreliable wireless links. An on-board GRU policy is the fallback when the connection is lost. |
| AgentComm-Bench (Bansal et al.) | 2026, arXiv | Benchmark for latency, packet loss and bandwidth collapse in cooperative embodied AI, including multi-agent waypoint navigation. |
| Decoupled Delay Compensation (Mednikov et al.) | 2026, arXiv | Plug-in state estimation for pre-trained MARL policies under delay and loss. |
| Should I Replan? Learning to Spot the Right Time in Robust MAPF Execution (Zahrádka et al.) | 2026, ICRA | ADG-based execution with delays (agent delays, not communication). |
| Path Coordination for … MAPF under Unforeseen Delays (Ye et al.) | 2025, IEEE T-ASE | Safety and liveness conditions under unforeseen delays, with deadlock repair. |
| Introducing Delays in MAPF (Kottinger et al.); Robust MAPD with Delays (Lodigiani et al.) | 2024 SoCS; 2023 ECMR | Agent-delay robustness. k-TP and p-TP are decentralized (token passing). |
| Robust and efficient communication in MARL (survey; Liu et al.) | 2026, Chaos | Survey of MARL communication under delay, perturbation and bandwidth limits. |

## S3. "multi-agent path finding with moving obstacles using predicted trajectories and uncertainty, online replanning on grids"

| Hit | Year / venue (record) | Bearing on gaps 2, 3 and 5 |
|---|---|---|
| Intent-aware spatiotemporal risk field for multi-AGV path planning with heterogeneous dynamic obstacles (Qiu et al.) | 2026, J. King Saud Univ. CIS | Transformer predictor for non-communicable obstacles "with calibrated uncertainty quantification", a risk map, risk-aware A* plus iterative conflict resolution. 5–10 agents. **Contradicts** "prediction of uncontrolled agents inside grid MAPF is nearly absent". Architecture (centralized or decentralized) unclear from the abstract. |
| MA-DyRoLT (Liang et al.) | 2026, Scientific Reports | MAPPO-based decentralized MAPF with an auxiliary pedestrian trajectory-prediction module and a prediction-based risk penalty. |
| Robust MAPF Method for Obstacles and Environmental Changes in Factory Environments (Park et al.) | 2026, Sensors | Guidance updates and selective replanning around observed obstacles. Compared with kR-MAPF. |
| WinkTPG (Yan et al.) | 2026, IEEE T-ASE | Execution framework with "deterministic guarantees under bounded uncertainty models and probabilistic guarantees under stochastic models" (timing uncertainty). |
| FICO (Li et al.) | 2025, arXiv | Closed-loop, receding-horizon MAPF system model with execution-time uncertainty. |
| Belief-Aware MAPF under Map Uncertainty (MAGIC; Parimi et al.) | 2026, arXiv | Shared belief over traversability. Static changes, not moving agents. |
| Decentralized trajectory planning for quadrotor swarm … goal convergence guarantee (Park et al.) | 2025, IJRR | Grid-MAPF waypoints plus decentralized trajectory planning. Convergence is guaranteed only with no dynamic obstacles and a fully connected network. |
| Learning-Based Motion Planning for Dynamic Environments (survey; Shen et al.) | 2026, arXiv | Survey; lists "safe and certifiable planning" as an open challenge. |

## S4. "deadlock detection and recovery in decentralized multi-robot path finding on graphs or grids"

| Hit | Year / venue (record) | Bearing on gap 6 (deadlock and congestion) |
|---|---|---|
| PRISM: Complete Online Decentralized MAPF with Rapid Information Sharing (Lee et al.) | 2025, arXiv | Claims a proof that PRISM "resolves and avoids all deadlock scenarios when possible" (decentralized, communication-based). |
| Improved decentralized cooperative MAPF for robots with limited communication (Maoudj et al.) | 2023, Swarm Intelligence | Decentralized, with livelock and deadlock avoidance mechanisms, up to 1,000 robots. |
| Deadlocks in Dense Lifelong MAPF: From Why to Adaptive Density Control (Teli et al.) | 2026, ICSCSA | Deadlock measurement around a fixed **decentralized learned policy**. Local repair and congestion-aware routing fail in the dispersed regime; density control helps. |
| Deadlock-Free Hybrid RL-MAPF Framework (Wang et al.) | 2025, arXiv | RL navigation plus on-demand MAPF when deadlock is detected. |
| Distributed Multi-Agent Navigation based on ORCA and Locally Confined MAPF (Dergachev et al.) | 2021, CASE | Deadlock detection triggers local MAPF (Push and Rotate, ECBS). |
| Deadlock Resolution and Recursive Feasibility in MPC-Based Multirobot Trajectory Generation (Chen et al.) | 2024, IEEE TAC | Continuous. Detection and resolution; "no stable deadlocks can exist under minor conditions". |
| Deadlock-Aware Control … Multiple Safety Constraints (Zhang et al.); Merry-Go-Round (Lee et al.); Adaptive Deadlock Avoidance via CBF risk (Zhang et al.) | 2025 T-RO; 2025 IROS; 2025 ICRA | Continuous CBF-based deadlock detection and avoidance. |
| Path Coordination … under Unforeseen Delays (Ye et al.) | 2025, IEEE T-ASE | Deadlock alleviation, prevention and repair, with proven liveness conditions. |

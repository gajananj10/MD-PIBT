"""Builds paper_catalogue.csv from hand-curated entries below.

Provenance per field:
  title/first author/year/venue: Consensus search record (data/consensus_search_records.jsonl) unless 'src' says otherwise.
  identifier/url: only filled when seen in this session (web search result, repository README); otherwise left 'UNVERIFIED'.
  contribution: paraphrase of the abstract in the Consensus record (not the full paper).
"""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__))
RECS = [json.loads(l) for l in open(os.path.join(H, "..", "data", "consensus_search_records.jsonl"))]

def rec(t, who=None):
    m = [o for o in RECS if t.lower() in o["title"].lower() and (who is None or who in o["meta"])]
    return m[0] if m else None

# (key, title-substring, categories, authors_override, identifier, url, repo, contribution, notes)
E_ = [
 ("stern2019","Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks","A",None,"UNVERIFIED","","","Unified terminology for MAPF assumptions/objectives; introduces the grid MAPF benchmark.","foundational, pre-2020"),
 ("sharon2015cbs","Conflict-based search for optimal multi-agent pathfinding","A",None,"UNVERIFIED","","","Conflict-Based Search (CBS): two-level optimal MAPF search.","foundational; Consensus lists year 2014 (online) for the AIJ article"),
 ("li2022lns2","MAPF-LNS2","A",None,"UNVERIFIED","","","Repairs colliding initial paths by large-neighbourhood search over subsets of colliding agents.",""),
 ("okumura2022pibt","Priority inheritance with backtracking","A;C",None,"UNVERIFIED","https://kei18.github.io/pibt2/","https://github.com/Kei18/pibt2","PIBT: one-step priority-inheritance planner for iterative/lifelong MAPF (journal version).","repo README: 'AIJ-22'"),
 ("okumura2023lacam","LaCAM: Search-Based Algorithm","A",None,"UNVERIFIED","https://kei18.github.io/lacam/","","Complete two-level lazy-constraint search for quick MAPF with hundreds+ agents.",""),
 ("okumura2023lacamstar","Improving LaCAM for Scalable","A",None,"UNVERIFIED","https://kei18.github.io/lacam2","","LaCAM*: anytime, eventually optimal LaCAM.",""),
 ("okumura2024lacam3","Engineering LaCAM*","A",None,"UNVERIFIED","https://kei18.github.io/lacam3/","https://github.com/Kei18/lacam3","Engineering improvements to LaCAM* for real-time, large-scale, near-optimal MAPF.",""),
 ("jiang2026mdpibt","Planning over MAPF Agent Dependencies","A;C",None,"arXiv:2603.23405","https://arxiv.org/abs/2603.23405","https://github.com/lunjohnzhang/MD-PIBT","MD-PIBT: plans over an agent dependency graph allowing multiple dependencies; generalises PIBT/EPIBT.","baseline of this PhD project; venue IROS 2026 per README"),
 ("li2021rhcr","Lifelong Multi-Agent Path Finding in Large-Scale Warehouses","C",None,"UNVERIFIED","","https://github.com/Jiaoyang-Li/RHCR","Rolling-Horizon Collision Resolution: lifelong MAPF as a sequence of windowed MAPF instances.","AAAI 2021 version (an AAMAS 2020 extended abstract also exists)"),
 ("jiang2024scaling","Scaling Lifelong Multi-Agent Path Finding to More Realistic Settings","C",None,"UNVERIFIED","","","Research-challenges paper from the 2023 League of Robot Runners winning approach.",""),
 ("chen2024traffic","Traffic Flow Optimisation for Lifelong","C",None,"UNVERIFIED","","","Congestion-aware guide paths (traffic flow optimisation) for lifelong MAPF.",""),
 ("zang2025ggo","Online Guidance Graph Optimization","C;D",None,"UNVERIFIED","","","Online guidance policy that adapts edge weights to real-time traffic to improve PIBT in lifelong MAPF.",""),
 ("morag2023failures","Adapting to Planning Failures in Lifelong","C;D",None,"UNVERIFIED","","","Handling planner failures/timeouts in lifelong MAPF.",""),
 ("liang2025rtlacam","Real-Time LaCAM for Real-Time MAPF","C;D",None,"UNVERIFIED","","","Real-time planning-and-execution variant of LaCAM with bounded per-step planning time.",""),
 ("jiang2025tenthousand","Deploying Ten Thousand Robots","C;H",None,"UNVERIFIED","","","Scalable imitation learning (SILLM) for lifelong MAPF with search-based augmentation.",""),
 ("sartoretti2019primal","PRIMAL: Pathfinding via Reinforcement","B;H",None,"UNVERIFIED","","https://github.com/gsartoretti/PRIMAL","Decentralised RL+IL policy for partially observable MAPF, up to 1024 agents.","foundational, pre-2020"),
 ("damani2021primal2","PRIMAL$_2$","B;C;H",None,"arXiv:2010.08184","https://arxiv.org/abs/2010.08184","https://github.com/marmotlab/PRIMAL2","Decentralised lifelong MAPF policy for dense structured (warehouse-like) maps; adds conventions/corridor reasoning.","arXiv id from web-search result list"),
 ("ma2021dhc","Distributed Heuristic Multi-Agent Path Finding with Communication","B;H;I",None,"UNVERIFIED","","https://github.com/ZiyuanMa/DHC","Deep Q-learning with graph-attention communication and heuristic-guidance channels for decentralised MAPF.","repo README does not cite paper"),
 ("ma2021dcc","Learning Selective Communication for Multi-Agent Path Finding","B;H;I",None,"arXiv:2109.05413","https://arxiv.org/abs/2109.05413","https://github.com/ZiyuanMa/DCC","Decision-causal selective communication: an agent talks to a neighbour only if that neighbour changes its decision.","arXiv id from repo README"),
 ("li2020gnn","Graph Neural Networks for Decentralized Multi-Robot Path Planning","B;H;I",None,"arXiv:1912.06095","https://arxiv.org/abs/1912.06095","https://github.com/proroklab/gnn_pathplanning","CNN+GNN policy imitating a centralised expert; learns what to communicate over a communication graph.","arXiv id from repo README"),
 ("li2022pico","Multi-Agent Path Finding with Prioritized Communication Learning","B;H;I",None,"UNVERIFIED","","","Learns priorities and priority-based communication topology to reduce collisions in decentralised MAPF.",""),
 ("lin2023sacha","SACHA","B;H",None,"UNVERIFIED","","","Soft actor-critic with heuristic-based attention for partially observable MAPF.",""),
 ("skrynnik2023switch","When to Switch","B;H",None,"UNVERIFIED","","","Switching between planning and learned policies for PO-MAPF without communication.",""),
 ("skrynnik2024follower","Learn to Follow","B;C;H","Alexey Skrynnik; Anton Andreychuk; Maria Nesterova; Konstantin Yakovlev; Aleksandr Panov","doi:10.1609/aaai.v38i16.29704","https://arxiv.org/abs/2310.01207","https://github.com/Cognitive-AI-Systems/learn-to-follow","Follower: per-agent heuristic search with congestion-aware costs + RL policy for local conflict resolution; decentralised lifelong MAPF.","DOI and authors from web-search snippet (BibTeX); not checked on doi.org"),
 ("skrynnik2024matslp","Decentralized Monte Carlo Tree Search","B;C;H;F",None,"arXiv:2312.15908","https://arxiv.org/abs/2312.15908","https://github.com/Cognitive-AI-Systems/mats-lp","MATS-LP: per-agent MCTS over neighbour joint actions guided by a learned policy/value (CostTracer).","arXiv id from repo README"),
 ("andreychuk2025mapfgpt","MAPF-GPT","B;H",None,"arXiv:2409.00134","https://arxiv.org/abs/2409.00134","https://github.com/CognitiveAISystems/MAPF-GPT","Transformer policy imitation-learned from large LaCAM expert dataset; decentralised, no communication.","Consensus renders first author's name in Cyrillic"),
 ("skrynnik2025pogema","POGEMA: A Benchmark Platform","B;H",None,"UNVERIFIED","","https://github.com/AIRI-Institute/pogema","Benchmark platform and evaluation protocol for (lifelong) partially observable MAPF.",""),
 ("he2024alpha","ALPHA: Attention-based Long-horizon","B;F;H",None,"arXiv:2310.08350","https://arxiv.org/abs/2310.08350","https://github.com/marmotlab/ALPHA","Graph-transformer policy combining local ground truth with fuzzy global info and short-term predictions of other agents' paths.","repo contents differ from paper era (see repository_analysis §6)"),
 ("veerapaneni2024improving","Improving Learnt Local MAPF Policies","B;H",None,"UNVERIFIED","","","Combines learnt local policies with heuristic search (e.g., CS-PIBT-style collision shielding) to improve success.",""),
 ("veerapaneni2025worksmarter","Work Smarter Not Harder","B;H",None,"UNVERIFIED","","","Simple imitation learning plus CS-PIBT outperforms large-scale IL for MAPF.",""),
 ("wang2025lns2rl","LNS2+RL","A;H",None,"UNVERIFIED","","","Uses MARL in the repair stage of LNS2.",""),
 ("sagirova2025srmt","SRMT: Shared Memory","B;C;H;I",None,"UNVERIFIED (arXiv preprint)","","","Shared recurrent memory transformer for implicit information sharing in decentralised lifelong MAPF.","preprint per Consensus"),
 ("yang2026mapfworld","MAPF-World","B;F;H",None,"arXiv:2508.12087","https://arxiv.org/abs/2508.12087","","Action world model predicting next local observation and neighbours' action intentions; fast policy + slow world model.","venue RA-L 2026 per Consensus; arXiv id from web search"),
 ("vyaltsev2026mastermind","Decentralized Master-Mind","B;F;H;I",None,"UNVERIFIED (arXiv preprint)","","","Iterative intent denoising to refine joint actions in decentralised MAPF with communication.","preprint"),
 ("vyaltsev2026learncomm","Learning to Communicate Locally for Large-Scale","B;H;I",None,"UNVERIFIED (arXiv preprint)","","","Learned local communication for large-scale decentralised MAPF.","preprint"),
 ("he2025social","Social behavior as a key to learning-based","B;H",None,"UNVERIFIED","","","Heterogeneous social-value-orientation behaviours to resolve learned-MAPF dilemmas.",""),
 ("shi2026forecastmapf","Forecast-MAPF","B;F;H;I",None,"UNVERIFIED","","","Predicts multi-step action sequences and communicates them to improve cooperation.","Consensus record only; web search could not locate it; VERIFY"),
 ("atzmon2020robust","Robust Multi-Agent Path Finding and Executing","G;I",None,"UNVERIFIED","","","k-robust MAPF plans plus robust execution policies, including under delayed communication.",""),
 ("shahar2021safe","Safe Multi-Agent Pathfinding with Time Uncertainty","G","Tomer Shahar; Shashank Shekhar; Dor Atzmon; Abdallah Saffidine; Brendan Juba; Roni Stern","JAIR 70:923-954","https://jair.org/index.php/jair/article/view/12397","","Complete and optimal A*+OD and CBS variants for MAPF with interval-bounded move durations.","authors/pages from web-search snippet"),
 ("ma2017delay","Multi-Agent Path Finding with Delay Probabilities","G",None,"UNVERIFIED","","","MAPF-DP: plans and execution policies under probabilistic delays.","pre-2020 foundational"),
 ("honig2019adg","Persistent and Robust Execution of MAPF Schedules","G",None,"UNVERIFIED","","","Action dependency graph (ADG) execution framework that preserves plan precedences under delays.","pre-2020 foundational"),
 ("berndt2023reorder","Receding Horizon Re-Ordering","G;D",None,"UNVERIFIED","","","Online re-ordering of passing orders (switchable ADG) in a receding horizon to recover from delays.",""),
 ("su2024btpg","Bidirectional Temporal Plan Graph","G",None,"UNVERIFIED","","","Temporal plan graph with switchable passing orders for more efficient robust execution.",""),
 ("okumura2021timeindep","Time-Independent Planning for Multiple Moving Agents","G;B",None,"UNVERIFIED","","","Time-independent (asynchronous, event-driven) planning model and algorithms.",""),
 ("zhang2024planexec","Planning and Execution in Multi-Agent Path Finding: Models and Algorithms","G;D",None,"UNVERIFIED","","","Optimises goal-achievement time (planning + execution) with interleaved planning/execution.",""),
 ("zhang2025concurrent","Concurrent Planning and Execution in Lifelong Multi-Agent Path Finding with Delay Probabilities","C;G",None,"UNVERIFIED","","","Concurrent planning and execution for lifelong MAPF under probabilistic delays.",""),
 ("liu2024execution","Multi-Agent Path Execution with Uncertainty","G",None,"UNVERIFIED","","","Feasibility check of remaining plans to guarantee conflict- and deadlock-free execution under uncertainty.",""),
 ("feng2024ses","A Real-Time Rescheduling Algorithm","G",None,"UNVERIFIED","","","Switchable-Edge Search: optimal re-scheduling of passing orders after delays.",""),
 ("nekvinda2021contingent","Contingent Planning for Robust","G",None,"UNVERIFIED","","","Contingent alternative paths around likely collision points under delays.",""),
 ("zhuang2025rlmapf","A Robust Lifelong Multi-Agent Path Finding With Active Conflict","C;G;B",None,"UNVERIFIED","","","Robust lifelong MAPF with active/passive conflict categories and decentralised execution.",""),
 ("zhang2026ppss","Path Passing Sequence Search","C;G",None,"UNVERIFIED","","","Passing-sequence search for lifelong MAPF under uncertain delays.",""),
 ("strawn2025cpsolver","Multi-Agent Path Finding Among Dynamic Uncontrollable Agents","D;E;F;G","Kegan J. Strawn; Thomy Phan; Eric Wang; Nora Ayanian; Sven Koenig; Lars Lindemann","arXiv:2507.22282","https://arxiv.org/abs/2507.22282","","CP-Solver: ECBS variant using a learned predictor of uncontrollable agents with conformal-prediction regions; statistical collision guarantees for one-shot MAPF.","PREPRINT; authors from web-search snippet"),
 ("parimi2026belief","Belief-Aware Multi-Agent Path Finding under Map Uncertainty","D;G",None,"UNVERIFIED (arXiv preprint)","","","MAPF with spatially correlated map-change uncertainty using beliefs over traversability.","preprint"),
 ("bogatarkan2025dmapf","A General Framework for Dynamic MAPF","D",None,"UNVERIFIED","","","Dynamic MAPF (agents enter/leave, obstacles move) via multi-shot ASP and tunnels.",""),
 ("dogru2025dpomapf","A Multitier Approach for Dynamic and Partially Observable","B;D",None,"UNVERIFIED","","","Defines DPO-MAPF (partially observable, unpredictably moving obstacles); centralised planning with decentralised execution.","ICAART 2025"),
 ("nordstrom2026astart","Time-dependent Risk-aware Distributed Multi-Agent Path Finder","B;D;E",None,"UNVERIFIED (preprint; Research Square)","","","A*+T: distributed planner anticipating other agents' positions in a time-dependent risk map.","preprint"),
 ("zhu2021interaction","Learning Interaction-Aware Trajectory Predictions","B;E;F;I",None,"doi:10.1109/LRA.2021.3061073","https://arxiv.org/abs/2102.05382","not found","RNN interaction-aware predictor learned from a centralised planner, used in decentralised MPC; communication-free.","DOI from web-search snippet (TU Delft repository); RA-L 6(2):2256-2263"),
 ("chivagil2025predictability","Predictability Awareness","B;E;F","Roman Chiva Gil; Daniel Jarne Ornia; Khaled A. Mustafa; Javier Alonso-Mora","AAMAS 2025 (p886)","https://aamas.csc.liv.ac.uk/Proceedings/aamas2025/pdfs/p886.pdf","","Adds predictability (KL between plan and prediction, from free energy) as an objective in multi-agent motion planning.","authors/venue from web-search snippet"),
 ("lindemann2023conformal","Safe Planning in Dynamic Environments Using Conformal Prediction","E;F;G",None,"UNVERIFIED","","","MPC with conformal prediction regions around trajectory predictions; probabilistic safety guarantees.",""),
 ("dixit2023adaptive","Adaptive Conformal Prediction for Motion Planning","E;F;G",None,"UNVERIFIED","","","Online adaptive conformal prediction for multistep predictions inside MPC.",""),
 ("huriot2025conformaldec","Safe Decentralized Multi-Agent Control using Black-Box Predictors","B;E;G",None,"UNVERIFIED","","","Decentralised CBF control whose restrictiveness adapts via conformal decision theory to observed prediction errors.",""),
 ("lekeufack2024cdt","Conformal Decision Theory","E;G",None,"UNVERIFIED","","","Conformal control of decision risk given imperfect predictions.",""),
 ("muthali2023reach","Multi-Agent Reachability Calibration","E;F;G",None,"UNVERIFIED","","","Calibrated prediction-error bounds (conformal quantile regression) for multi-agent forecasts.",""),
 ("salzmann2020trajectron","Trajectron++","F",None,"UNVERIFIED","","","Graph-structured, dynamically feasible multi-agent trajectory forecasting.",""),
 ("yuan2021agentformer","AgentFormer","F",None,"UNVERIFIED","","","Transformer jointly modelling time and social dimensions for multi-agent forecasting.",""),
 ("rudenko2020survey","Human motion trajectory prediction: a survey","F",None,"UNVERIFIED","","","Survey of human motion trajectory prediction.",""),
 ("shi2024mtrpp","MTR++","F",None,"UNVERIFIED","","","Multi-agent motion prediction with symmetric scene modelling and intention queries.",""),
 ("kondo2024rmader","Robust MADER: Decentralized Multiagent Trajectory Planner Robust to Communication Delay in Dynamic Environments","B;D;G;I","Kota Kondo; Reinaldo Figueroa; Juan Rached; Jesus Tordesillas; Parker C. Lusk; Jonathan P. How (order per arXiv; verify)","arXiv:2303.06222","https://arxiv.org/abs/2303.06222","https://github.com/mit-acl/rmader","Delay-check + two-step publication for safe asynchronous decentralised trajectory planning under communication delay.","RA-L 9(2):1476-1483, 2024 per web snippet; Consensus year 2023; ICRA 2023 version also exists"),
 ("senbaslar2024dream","DREAM: Decentralized Real-Time","B;D;E;G",None,"UNVERIFIED","","","Probabilistic decentralised planning with interactive dynamic-obstacle behaviour models.",""),
 ("senbaslar2022async","Asynchronous Real-time Decentralized Multi-Robot Trajectory Planning","B;G;I",None,"UNVERIFIED","","","Overconstraining/constraint-discarding for asynchronous planning with best-effort (dropped/delayed) messages.",""),
 ("senbaslar2023rlss","RLSS","B;I",None,"UNVERIFIED","","","Networkless decentralised planning using linear spatial separations.",""),
 ("park2023dlsc","DLSC","B;D",None,"UNVERIFIED","","","Distributed planning with dynamic linear safe corridors and mode-based subgoals for deadlock resolution.",""),
 ("park2025goalconv","Decentralized trajectory planning for quadrotor swarm in cluttered environments with goal convergence","B;D",None,"UNVERIFIED","","","Decentralised planning with goal-convergence guarantee in maze-like environments.",""),
 ("lee2025mcswarm","MC-Swarm","B;I",None,"UNVERIFIED (arXiv preprint)","","","Minimal-communication asynchronous swarm planning with deadlock-resolution guarantee.","preprint"),
 ("grover2023deadlock","The Before, During, and After of Multi-robot Deadlock","B;G","Jaskaran Grover; Changliu Liu; Katia Sycara","doi:10.1177/02783649221074718","https://arxiv.org/abs/2206.01781","","Characterises CBF deadlocks as force equilibria; provably correct decentralised deadlock resolution.","IJRR 42(6):317-336, 2023 per researchr snippet; Consensus year 2022"),
 ("chen2024deadlockmpc","Deadlock Resolution and Recursive Feasibility","B;G",None,"UNVERIFIED","","","Distributed MPC with recursive feasibility and deadlock resolution.",""),
 ("wu2024sogm","Decentralized Multi-Agent Trajectory Planning in Dynamic Environments with Spatiotemporal","B;D;E",None,"UNVERIFIED","","","Decentralised MAV planning using forecasted spatiotemporal occupancy grid maps.",""),
 ("everett2021pedestrian","Collision Avoidance in Pedestrian-Rich Environments","B;E;H",None,"UNVERIFIED","","","GA3C-CADRL-style RL collision avoidance among pedestrians and robots.",""),
 ("fan2020distributed","Distributed multi-robot collision avoidance via deep reinforcement learning for navigation in complex","B;H",None,"UNVERIFIED","","","Sensor-level decentralised RL collision avoidance policy.",""),
 ("liu2021dsrnn","Decentralized Structural-RNN","E;H",None,"UNVERIFIED","","","Structural-RNN-based RL for crowd navigation under partial observability.",""),
 ("liu2020mapper","MAPPER","B;D;H",None,"UNVERIFIED","","","Evolutionary RL for decentralised PO multi-agent planning in mixed dynamic environments.",""),
 ("bui2026teamconnected","Multi-Agent Pathfinding Under Team-Connected Communication Constraint","A;I",None,"UNVERIFIED","","","MAPF requiring team connectivity throughout; adaptive path expansion with dynamic leaders.",""),
 ("fioravantes2026commtree","Exact Algorithms for Multiagent Path Finding with Communication Constraints on Tree-Like Structures","A;I",None,"UNVERIFIED","","","Complexity/exact algorithms for MAPF with communication constraints on tree-like graphs.","AAAI 2025 version also listed"),
 ("saboia2022achord","ACHORD","I",None,"UNVERIFIED","","","Communication-aware multi-robot exploration with intermittent connectivity.",""),
 ("nebel2019implicit","Implicitly Coordinated Multi-Agent Path Finding under Destination Uncertainty","B;I;F",None,"UNVERIFIED","","","Conditions and complexity for implicitly coordinated MAPF without communication when destinations are not common knowledge.","pre-2020 foundational"),
 ("ballotta2025commdelay","Safe Distributed Control of Multi-Robot Systems With Communication Delays","B;G;I",None,"UNVERIFIED","","","Distributed CBFs guaranteeing safety under communication delays.",""),
 ("wang2025survey","Where Paths Collide","A;H",None,"UNVERIFIED (arXiv preprint)","","","Survey of classical and learning-based MAPF.","preprint"),
]
rows = []
for k, t, cat, auth, ident, url, repo, contrib, notes in E_:
    r = rec(t)
    if r is None:
        raise SystemExit("no record for " + t)
    m = r["meta"].split(", ")
    first = m[0]; year = m[1]; venue = ", ".join(x for x in m[3:]) if len(m) > 3 else ""
    WHO = {"sharon2015cbs": "Sharon", "ma2017delay": "Hang Ma"}  # disambiguate homonymous/substring titles
    if k in WHO:
        r = rec(t, WHO[k])
        m = r["meta"].split(", "); first, year, venue = m[0], m[1], ", ".join(m[3:])
    preprint = "yes" if ("arXiv" in venue or "Research Square" in venue or "preprint" in ident) else "no"
    ver = []
    ver.append("bib: Consensus record" + ("; web-search snippet" if auth or ident.startswith(("doi:", "JAIR", "AAMAS")) else ""))
    ver.append("identifier: " + ("UNVERIFIED" if ident.startswith("UNVERIFIED") else "seen in session (not resolved on doi.org)"))
    rows.append(dict(key=k, title=r["title"], authors=auth or f"{first} (full author list not verified)", year=year,
                     venue_per_record=venue, preprint=preprint, identifier=ident, official_url=url, repository=repo,
                     categories=cat, main_contribution_from_abstract=contrib, verification=" | ".join(ver), notes=notes,
                     consensus_record=r["url"]))
out = os.path.join(H, "..", "paper_catalogue.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), "rows ->", out)

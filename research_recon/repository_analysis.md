# Repository analysis

**Scope and method.** Each repository was shallow-cloned (`git clone --depth 1`) into a scratch directory on 2026-12-21. The exact commit
of each clone is recorded in [`data/repositories_inspected.csv`](data/repositories_inspected.csv). Source files were read, and grepped where
noted, to answer the Task 4 questions.

**No repository was built, installed or executed.** Nothing here should be read as "tested" or "reproduced". Every statement about behaviour is
a reading of source code at the recorded commit.

Labels used throughout (mapped to the claim classes defined in [README.md](README.md#claim-classification)):

* **[R]** = **Repository verified**: what the code at that commit does (source read, not executed).
* **[P-FT]** = **Full-text verified**: stated in the full paper; the copy inspected is named in `top_15_technical_analysis.md`.
* **[P-AB]** = **Abstract verified**: stated in the abstract (Consensus record or arXiv abstract page) or the README only.
* **[I]** = my interpretation. It is not a claim made by the authors.

*Revision note (same day, second pass).* The first version of this file was written before the full texts were accessible. It labelled
paper statements [P] and marked several code–paper questions **Unverified**. After the network change described in the README, the full texts
of the top-15 papers were read. The affected items are updated below, and each update is marked **(updated after full-text check)**.

Depth of inspection differs by repository: **deep** (core algorithm files read), **medium** (key files grepped and selected functions read) or
**shallow** (README and file layout only).

---

## 1. Summary table

| Repository (commit) | Paper | Language | Depth | Official? | Environments / data shipped | Evaluation scripts | Baselines shipped |
|---|---|---|---|---|---|---|---|
| AIRI-Institute/pogema (a655e6a) | POGEMA (benchmark platform; ICLR 2025 per Consensus record) | Python | medium | yes: README is the POGEMA project page | grid environment, map generators, wrappers | via separate toolbox (not inspected) | A* policy (`a_star_policy.py`) |
| Cognitive-AI-Systems/learn-to-follow (050909b) | Learn to Follow / Follower, AAAI 2024 | Python, C++ (pybind) | deep (planning, preprocessing, C++ planner) | yes: AIRI-Institute/learn-to-follow README redirects here | POGEMA maps: random, mazes, den520d, Paris_1, warehouse (`env/*.yaml`); trained checkpoints | `eval.py`, `experiments/*/*.yaml` | **none** (configs list Follower and FollowerLite only) |
| Cognitive-AI-Systems/mats-lp (03d7e5f) | MATS-LP, AAAI 2024 | C++ (pybind), Python | deep (`mcts.cpp`, `MCTSCost2Go.cpp`, `environment.h`) | yes: README links arXiv 2312.15908 | random, mazes, warehouse maps; `cost-tracer.onnx` | `main.py` (single runs) | PPO-only mode switch (`cfg.ppo_only`) |
| CognitiveAISystems/MAPF-GPT (d630744) | MAPF-GPT, AAAI 2025 | Python, C++ | medium (tokenizer, observation generator, eval configs) | yes: README links arXiv 2409.00134 | dataset and weights hosted on Hugging Face (links in README, not downloaded); LaCAM expert data generation under `dataset/lacam` | `benchmark.py`, `eval_configs/01..05` | **none** (configs list MAPF-GPT-2M and -6M only) |
| ZiyuanMa/DHC (59286cb) | DHC, ICRA 2021 | Python (PyTorch) | medium | probably: first-author account; README does not cite the paper | random-map generator; `test_set/` instances | `test.py` | none |
| ZiyuanMa/DCC (98516c9) | DCC, RA-L (Crossref issued year 2022; arXiv v1 2021) | Python (PyTorch) | deep (`model.py` communication, `environment.py` step) | yes: README "Original code … for paper" (arXiv 2109.05413) | `test_set/` (40×40 and 80×80 maps, 4–128 agents, density 0.3) | `test.py` | none |
| marmotlab/PRIMAL2 (49f7587) | PRIMAL2, RA-L 2021 | Python, C++ (ODrM* expert) | medium (`Primal2Observer.py`, `Env_Builder.py`) | yes (README title) | map generator; plots folders | `Runner.py` / `driver.py` | ODrM* used as the IL expert |
| gsartoretti/PRIMAL (b2c9709) | PRIMAL, RA-L 2019 | Python, C++ | shallow | yes (README) | – | notebooks | – |
| marmotlab/SCRIMP (df3e7d9) | SCRIMP (IROS 2023 per bibliography; not re-verified) | Python | shallow | yes (README names algorithm) | `mapf_gym.py` | `eval_model.py` | – |
| marmotlab/ALPHA (6b6cce8) | ALPHA, ICRA 2024 | Python, C++ | shallow | **caveat**: see §6 | – | – | – |
| proroklab/gnn_pathplanning (7a5a2ae) and magat_pathplanning (113af0f) | GNN path planning (IROS 2020) and MAGAT (RA-L 2021 per README) | Python | shallow (configs) | yes (README) | dataset download scripts | `scripts/test_DMap.sh`, `statistic_analysis/` | ECBS expert config (`dcp_ECBS.json`) |
| mit-acl/rmader (c8d01db) | Robust MADER, RA-L 2024 (Crossref); earlier conference version cited in the paper, venue not verified | C++ (ROS), Python | medium (`rmader_ros.cpp` replan loop, obstacle scripts) | yes (README) | ROS simulation scripts (`dynamic_forest.py`, `dynamic_corridor.py`, `high_bay.py`) | `run_many_sims_multi_agent.py` | MADER variants via parameters (not verified) |
| Jiaoyang-Li/RHCR (d009a3b) | RHCR, AAAI 2021 | C++ | shallow (README options) | yes | maps (sorting, kiva) | CLI `lifelong` | windowed solvers PBS, ECBS, WHCA… (README) |
| Kei18/pibt2 (faab5b9); Kei18/lacam3 (1c3ecf8) | PIBT (AIJ 2022); LaCAM* engineering (AAMAS 2024) | C++ | shallow | yes (README) | MAPF benchmark maps | scripts in repo | – |
| lunjohnzhang/MD-PIBT (650da4d) | MD-PIBT (IROS 2026) | C++, Python | **deep** (studied in Stages 1–9 of `research/`) | yes (README) | one-shot small and large agents; lifelong | yes | PIBT/EPIBT modes |

---

## 2. POGEMA: the execution model shared by Follower, MATS-LP and MAPF-GPT

`pogema/envs.py::move_agents` implements three collision systems. The default `GridConfig.collision_system` is `'priority'`
(`pogema/grid_config.py:21`).

* **`priority`** [R]: agents are moved **sequentially in index order**. `Grid.move` moves an agent only if the target cell is obstacle-free and
  currently unoccupied; otherwise the agent stays put.
* **`block_both`** [R]: if two agents target the same cell, or an agent targets a cell that is currently occupied, the move is blocked.
* **`soft`** [R]: edge conflicts (swaps) revert both moves to "stay". Vertex conflicts are reverted iteratively (`_revert_action`), and
  the agents then move without further checks.

Which mode each method uses:

* **Follower:** every experiment config uses `collision_system: soft` (`experiments/*/*.yaml`). The shipped model configs use `priority`
  (`model/follower/config.json:158`).
* **MAPF-GPT:** `example.py` uses `collision_system="soft"`.
* **MATS-LP:** `env/create_env.py` fixes `collision_system: Literal['soft']`.

* **Paper side (updated after full-text check) [P-FT].**
  * The official AAAI-24 Follower paper states: "we utilize the environmental conflict-handling mechanism from PRIMAL2 – when two or more
    agents decide to move to the same cell, only one of them succeeds while the rest stay put."
  * MATS-LP states: "We assume that the outcomes of the actions are deterministic and no inaccuracies occur when executing the actions."
* **Possible paper–code difference [I, Not verified].** The paper's wording ("only one of them succeeds") describes `priority`-like
  semantics. Follower's experiment configs set `collision_system: soft`, whose vertex-conflict handling reverts moves iteratively. I did not
  trace whether `soft` lets exactly one agent succeed in every case, so I cannot say whether the two match. Checking this needs either running
  the environment or a closer reading of `_revert_action`.

**[I] Consequence for safety claims.** In these benchmarks, inter-agent collisions are *prevented by the simulator*: it resolves conflicting
moves centrally at each step. A learned decentralized policy is therefore never exposed to the consequence of an unsafe joint action, except as
lost progress. "Collision-free" results for methods evaluated this way say nothing about whether the policy, executed decentralised on real
robots without a central conflict resolver, would be collision-free. (updated after full-text check) Follower's own paper confirms that the
environment arbitrates conflicts (quote above). None of the full texts read for Follower, MATS-LP or MAPF-GPT claims a collision-safety
guarantee for the policy itself. MAPF-GPT's Appendix E states that it "lacks theoretical guarantees".

---

## 3. Learn to Follow (Follower)

* **Planning component [R]**
  * `follower/planning.py` and `follower_cpp/planner.h` give each agent **its own** A*-based planner instance (`Planner.update`).
  * The planner's edge cost has two terms:
    * a static penalty matrix precomputed from map geometry (`precompute_penalty_matrix(obs_radius)`, `planner.h:177–191`);
    * a *dynamic* cost `num_occupations[x][y]`, which is incremented every time the agent **observes another agent** in a cell of its
      field of view (`update_occupations`, `planner.h:209–225`).
  * The dynamic cost is reset when the agent's goal changes (`reset_dynamic_cost`).
* **Observation [R]:** local window with `obs_radius = 5` (`training_config.py:22`) and `observation_type: POMAPF`.
* **Communication [R]:** none found. Planner inputs are the agent's own observation, position and goal. **[P-FT]** The paper agrees: "our
  work assumes that the agents cannot reliably communicate with each other or a central unit"; "When observing them, no communication
  occurs".
* **Prediction [I]:** none in the forecasting sense. The congestion term is a *historical, observation-count* heat map, not a model of where
  neighbours will be.
* **Paper vs code:** [P-FT] the paper uses "heuristic search for long-term planning and reinforcement learning for short-term conflict
  resolution". Its dynamic cost (Eq. 4) counts the timesteps at which "some agent was observed (by the current agent) at cell c". This
  matches `num_occupations`. The code matches this division: the RL policy (`follower/model.py`) acts on
  observations augmented with the planned path (`FollowerWrapper`) and receives a small intrinsic reward (`intrinsic_target_reward = 0.01`) for
  reaching sub-goals on that path.
* **Gaps [R]:** no baselines (PRIMAL2, SCRIMP, RHCR, etc.) are shipped. Paper-level comparisons cannot be regenerated from this repository alone.

## 4. MATS-LP (decentralized MCTS)

* **Decentralization [R]**
  * `Decentralized_MCTS::act` runs one tree search per agent, in parallel threads.
  * `find_and_sort_agents` selects the agent's "neighbourhood": agents within `obs_radius` that are reachable by BFS within
    `merging_range` steps.
* **Information used about neighbours [R]**
  * `MCTSCost2Go::run` calls `env.add_agents(env_, active_agents_)`, which copies the full `Agent` structs of the neighbours from the global
    environment (`environment.h:162–167`). Those structs include each neighbour's **current goal and goal sequence** (`all_goals`,
    `cur_goal_id`; see `set_next_goal`).
  * Inside the search, the first `agents_to_plan` agents branch over all actions. The others are fixed to the argmax of the learned policy
    (`evaluate_node`, `MCTSCost2Go.cpp:51–62`).
* **[I] Interpretation**
  * Each agent's local search assumes it knows its neighbours' goals and simulates their behaviour with a shared learned policy (CostTracer).
    This is a *model-based intention prediction*, but conditioned on privileged goal information.
  * **(updated after full-text check) [P-FT]** The paper states this explicitly: "We assume that each agent is aware of the global goals of
    other agents visible to them at the current moment." Its intrinsic MDP is built from "agents within the field of view, and their current
    targets". Joint actions are enumerated only for "the closest 3 agents, including the main agent". **Code and paper agree** on this point.
* **Communication [R]:** no message passing. Information is read from the shared simulator state.

## 5. MAPF-GPT

* **Observation tokens [R]** (`dataset/tokenizer/tokenizer.py:49–90`, `mapf_gpt/observation_generator.cpp`). Each neighbour within the
  observation window contributes:
  * its relative position;
  * its **relative goal**;
  * its last `num_previous_actions = 5` actions;
  * a 4-bit `next_action` mask.
* **`next_action` [R]:** `ObservationGenerator::update_next_action` computes, **for the neighbour**, which of the 4 moves decreases that
  neighbour's cost-to-go to *its own goal* (`observation_generator.cpp:412–430`).
* **[I] Interpretation**
  * MAPF-GPT's input contains a hand-crafted **greedy-intention feature for each neighbour**, which presupposes knowing the neighbours' goals.
  * The paper describes the model as decentralized under partial observability [P, abstract]. In implementation terms, the "partial
    observability" is spatial: radius-limited. Goal information about observed neighbours is available.
  * An ablation switch `mask_goal` exists in the tokenizer config.
  * **(updated after full-text check) [P-FT]** The paper describes the same encoding. Each of up to 13 agents in the 11×11 field of view gets
    10 tokens: "2 for the current position, 2 for goal location, 5 for action history, and 1 for the next greedy action". The paper reports
    ablations "noGoal", "noGA", "noAH" and no cost-to-go, and states that masking the greedy action and cost-to-go "degrades the performance".
    I did not extract the numeric ablation results. **Code and paper agree** on the observation design.
* **Data:** expert demonstrations come from LaCAM (`dataset/lacam/`). The dataset and weights are on Hugging Face. They were **not downloaded**.

## 6. ALPHA

* The README states: "ALPHA graph information and graph network **on the PRIMAL3 backbone** (environment, rewards, PIBT shielding, PPO)".
* `git fetch --unshallow` shows the repository history contains **a single commit** (6b6cce8, 2026-09-30, "ALPHA on the PRIMAL3 backbone").
* `model.py` contains an "svo_output" head (social-value-orientation action distribution). [I] That suggests code from later work (cf.
  "Social behavior as a key to learning-based MAPF dilemmas", AIJ 2025 per Consensus).
* **Finding [R]:** the public repository does not contain a version identifiable as the ICRA 2024 ALPHA implementation. Its README describes
  PIBT shielding and a PRIMAL3 backbone, which the 2024 abstract does not mention [P-AB; the ALPHA full text was not read]. **Code–paper correspondence cannot be established.**

## 7. DHC and DCC (communication-based RL)

* **Environment [R]:** `environment.py::step` applies three checks, in this order:
  1. out-of-map and obstacle moves are cancelled;
  2. swaps are cancelled for both agents;
  3. vertex conflicts are resolved.

  Cancelled moves receive the `collision` reward (−0.5). As in POGEMA, the simulator prevents collisions.
* **Observation [R]:** 6 channels of size (2r+1)² with `obs_radius = 4`: agents, obstacles, and 4 heuristic channels for the agent's own goal.
* **DHC communication [R]**
  * `configs.py` sets `max_comm_agents = 3` (including the agent itself) and uses a 2-layer, 2-head attention communication block.
  * The default `communication = False` at line 1 of `DHC/configs.py` is a flag whose effect was not traced. **Do not infer the paper setting from it.**
* **DCC selective communication [R]** (`model.py:155–218`)
  * For each agent i and each neighbour j in its field of view, the model recomputes i's greedy action with j **removed** from i's
    observation.
  * i communicates with j only if i's action changes (`diff_action_mask`).
  * Messages pass through request and reply attention layers *within the same forward pass*.
* **[I]**
  * Communication is modelled as **instantaneous, lossless and synchronous**. There is no delay, drop or bandwidth model in the code.
  * Inference is computed in one batched network call for all agents. That is logically decentralized, but executed centrally.

## 8. PRIMAL2

* **Observation [R]** (`Primal2Observer.py`): `8 + num_future_steps` channels with `num_future_steps = 3`. The last three channels
  ("astar maps") contain, for every *other* agent, its next 3 positions along a **single-agent shortest path to its own goal**
  (`get_astar_map`). These are summed over all other agents and cropped to the agent's field of view (lines 66–75).
* **[I]**
  * This is an explicit, hand-crafted **intention forecast** that assumes known goals and shortest-path behaviour.
  * Because the projected paths of *all* other agents are summed before cropping, an agent can "see" predicted cells of agents whose
    *current* position lies outside its field of view. In implementation terms, that is information beyond local sensing.
  * **(updated after full-text check) [P-FT]** The paper describes "n_pred (here, 3) A* maps" giving "the future position of nearby agents,
    one per time step, predicted from single-agent A*". These are generated "under the assumption that each agent is alone in the world", and
    in practice "would only require agents locally share goal information with their neighbors". It also says explicitly that PRIMAL2 uses no
    explicit communication.
  * **Difference [I].** The paper speaks of *nearby* agents within the agent's field of view. The code sums the forecasts of *all* agents
    and then crops. Predicted cells of agents currently outside the field of view can therefore appear. This is minor, but it is a difference
    in the information assumed.
* **Collision handling [R]:** `Env_Builder.py:676–722` classifies obstacle/out-of-bounds, swap and cell-wise collisions before moving.

## 9. Robust MADER

* **Delay-check protocol [R]** (`rmader_ros.cpp:583–660`), executed after a successful optimization:
  1. Publish the new trajectory as *not yet committed*.
  2. Repeatedly run `delayCheck` against received trajectories for `delay_check` seconds, or an adaptively estimated duration if
     `is_adaptive_delaycheck`.
  3. Only if every check passes, commit the trajectory (`addTrajToPlan_with_delaycheck`) and publish it as committed.
  4. Otherwise keep the previously committed trajectory.

  `findAdaptiveDelayCheck` counts messages whose measured delay exceeded `delay_check_` ("missed messages") and adapts the check duration as a
  moving average.
* **[I]** This matches the paper [P-FT]: "safety by … a Delay Check step, a two-step trajectory publication scheme, and … trajectory-storing-
  and-checking". **(updated after full-text check)** The paper states: "RMADER requires a bound on the maximum communication delay to ensure
  safety and does not handle complete communication drops." Its recursive-feasibility proof (Proposition 1) holds "within the bound of maximum
  communication delays". The code measures violations of that bound (missed messages) but cannot enforce it. This is consistent with the
  stated assumption.
* **Dynamic obstacles [R]**
  * The simulation scripts (`scripts/dynamic_forest.py:162–191`, `dynamic_corridor.py`, `high_bay.py`) publish each obstacle with
    `is_agent=False` together with its **exact analytic future trajectory** as symbolic `sin`/`cos` expressions (`dynamic_trajectory_msg.function`).
  * A predictor exists in `rmader/other/predictor*.cpp`, but **it is not built into the main node** (`CMakeLists.txt` builds
    `rmader_node` from `rmader_node.cpp`, `rmader_ros.cpp` and `rmader.cpp`).
* **Paper side [P-FT]:** the simulated obstacles "follow randomized trefoil trajectories". In the extracted text I did not find how the
  agents obtain the obstacles' future trajectories (**Not verified** from the paper).
* **[I]** In the shipped simulation pipeline, dynamic-obstacle "prediction" is ground truth. Robustness to *prediction error* for
  non-communicating obstacles is therefore not exercised by these scripts. Hardware experiments may differ; not checked.

## 10. RHCR, PIBT, LaCAM3 and MD-PIBT (classical / lifelong)

* **RHCR [R, README]:** CLI parameters `simulation_window` (replanning period h) and `planning_window` (window w). Solvers include PBS and
  ECBS. Centralized, full observability, synchronous discrete time.
* **pibt2 and lacam3 [R, README]:** official C++17 implementations for the AIJ 2022 PIBT journal paper and the AAMAS 2024 LaCAM* engineering
  paper. Centralized. Both build on the author's grid-pathfinding library.
* **MD-PIBT:** examined in depth in this project's earlier stages; see `research/00_STAGE1-3_baseline_inspection.md`. It is a centralized,
  windowed, synchronous planner for one-shot and lifelong MAPF (pebble, rotation and large agents).

---

## 11. Cross-cutting observations (all [I], derived from §§2–10)

1. **Collision safety in learned decentralized MAPF is enforced by the simulator.** POGEMA (all modes), DHC/DCC and PRIMAL2 all resolve or
   cancel conflicting moves centrally before applying them. A policy's own collision rate is at best reported as a statistic. A truly
   decentralized deployment needs a separate safety layer. ALPHA's README mentions "PIBT shielding", which is one such layer.
2. **"Partial observability" usually means a spatially limited window, not hidden intent.** Several learned methods give agents their
   neighbours' goals or goal-derived intent features:
   * MAPF-GPT: relative goal and greedy-move mask;
   * MATS-LP: neighbour goals copied into the search;
   * PRIMAL2: shortest-path forecasts of other agents.
3. **Communication is idealised where present:** DCC and DHC have no delay, loss or bandwidth model. RMADER is the only inspected
   repository that models delay explicitly.
4. **Dynamic obstacles are absent from the grid-MAPF learning benchmarks inspected.** Where they are present (RMADER), their future
   trajectories are provided exactly.
5. **Baselines are not shipped** with Follower or MAPF-GPT. Comparative tables cannot be regenerated from those repositories alone.

These observations are the main repository-level input to [`preliminary_research_gaps.md`](preliminary_research_gaps.md).

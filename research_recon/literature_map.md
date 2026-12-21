# Literature map

Every paper is referenced by its catalogue key; full records are in [`paper_catalogue.csv`](paper_catalogue.csv).

Labels used throughout (mapped to the claim classes defined in [README.md](README.md#claim-classification)):

* **[A]** = **Abstract verified**: paraphrase of the paper's abstract as given in its Consensus search record. Algorithmic details,
  guarantees and limitations are **not** inferred from these.
* **[FT]** = **Full-text verified**: checked in the full paper (top-15 only; see
  [`top_15_technical_analysis.md`](top_15_technical_analysis.md)).
* **[R]** = **Repository verified**: source read at a recorded commit, not executed (see [`repository_analysis.md`](repository_analysis.md)).
* **[MD]** = **Metadata only**: bibliographic data only.
* **[I]** = my own interpretation or synthesis. **[I]** statements are hypotheses for the gap analysis, not findings.

Bibliographic fields (authors, venue, year, DOI) and their verification status are in `paper_catalogue.csv` and
`data/doi_verification_status.csv`. They are not repeated here.

**Coverage caveat.** The corpus comes from 11 Consensus searches (409 unique records, saved in `data/consensus_search_records.jsonl`) plus
targeted web searches. It is a reconnaissance sample, **not a systematic review**: there was no snowballing through reference lists, and full
full texts were read only for the top 15 papers (second pass). Important omissions are likely, especially in:

* continuous-space multi-robot planning (e.g. MADER and EGO-Swarm-style planners, of which only RMADER, DREAM and LSC/DLSC are included);
* MARL theory;
* non-English venues.

---

## Category overview

| Cat. | Name | # in catalogue | Representative keys |
|---|---|---|---|
| A | Classical MAPF | 12 | stern2019, sharon2015cbs, li2022lns2, okumura2022pibt, okumura2023lacam, okumura2024lacam3, jiang2026mdpibt |
| B | Decentralized MAPF / multi-robot navigation | 43 | sartoretti2019primal, damani2021primal2, skrynnik2024follower, skrynnik2024matslp, andreychuk2025mapfgpt, kondo2024rmader, grover2023deadlock |
| C | Lifelong MAPF | 16 | li2021rhcr, okumura2022pibt, jiang2024scaling, chen2024traffic, zang2025ggo, skrynnik2024follower, zhang2025concurrent |
| D | Dynamic MAPF / online replanning | 16 | strawn2025cpsolver, dogru2025dpomapf, bogatarkan2025dmapf, berndt2023reorder, liang2025rtlacam, morag2023failures |
| E | Predictive multi-agent navigation | 13 | zhu2021interaction, chivagil2025predictability, lindemann2023conformal, huriot2025conformaldec, strawn2025cpsolver, wu2024sogm |
| F | Intention and trajectory prediction | 16 | salzmann2020trajectron, yuan2021agentformer, shi2024mtrpp, rudenko2020survey, he2024alpha, yang2026mapfworld |
| G | Robust and uncertainty-aware MAPF / execution | 27 | atzmon2020robust, shahar2021safe, ma2017delay, honig2019adg, su2024btpg, feng2024ses, liu2024execution |
| H | Learning-based coordination | 28 | PRIMAL family, DHC/DCC, li2020gnn, Follower, MATS-LP, MAPF-GPT, jiang2025tenthousand, veerapaneni2025worksmarter |
| I | Communication-aware / -free coordination | 19 | ma2021dcc, li2020gnn, atzmon2020robust, kondo2024rmader, senbaslar2022async, bui2026teamconnected, nebel2019implicit |

Papers belong to several categories, so counts overlap.

---

## A. Classical MAPF

* **Definitions and benchmarks:** stern2019 [A] standardises terminology (vertex, edge and swap conflicts; sum-of-costs and makespan) and the
  grid benchmark that most later work uses.
* **Optimal and bounded-suboptimal search:** CBS (sharon2015cbs) is the dominant two-level framework.
* **Fast suboptimal and anytime methods:**
  * LNS repair (li2022lns2);
  * PIBT, a one-step priority-inheritance rule (okumura2022pibt);
  * LaCAM, LaCAM* and their engineering refinements (okumura2023lacam, okumura2023lacamstar, okumura2024lacam3);
  * MD-PIBT (jiang2026mdpibt), which generalises PIBT to multiple dependencies. It is this project's baseline.
* **Assumptions [I]:** centralised planner, full observability, synchronous discrete time, perfect execution. These methods are the experts
  and baselines that nearly all learned decentralised methods imitate or compare to:
  * MAPF-GPT trains on LaCAM data [R];
  * PRIMAL and PRIMAL2 use ODrM* [R];
  * GNN/MAGAT use ECBS [R].

## B. Decentralized MAPF and multi-robot navigation

There are two largely disjoint communities **[I]**.

1. **Grid MAPF with learned local policies**
   * PRIMAL, PRIMAL2, DHC, DCC, GNN/MAGAT, SCRIMP, SACHA, Follower, MATS-LP, MAPF-GPT, SRMT and MAPF-World.
   * Agents observe a local window (radius 4–5 in the repositories inspected [R]) and act one step at a time.
   * The simulator resolves collisions centrally [R].
   * Typical metrics are success rate and sum-of-costs or throughput on POGEMA-style maps.
2. **Continuous-space trajectory planning**
   * RMADER, the DREAM / asynchronous / RLSS line, LSC/DLSC and goal-convergence planners, MC-Swarm, CBF-based deadlock work
     (grover2023deadlock, chen2024deadlockmpc), and RL collision avoidance (everett2021pedestrian, fan2020distributed).
   * These methods argue safety analytically: safe corridors, separating hyperplanes, CBFs, delay checks.
   * Deadlock and goal convergence are recognised theoretical problems here [A: grover2023deadlock, park2025goalconv, lee2025mcswarm].

**[I]** Grid-MAPF learning work mostly treats safety as a simulator responsibility and deadlock as a performance issue. The continuous
community treats both as properties to prove. Hybrids that bridge the two are beginning to appear:

* CS-PIBT shielding of learned policies (veerapaneni2024improving, veerapaneni2025worksmarter) [A];
* "PIBT shielding" in the current ALPHA code [R].

## C. Lifelong MAPF

* **RHCR** (li2021rhcr): windowed re-solving.
* **PIBT-family planners:** the default in large-scale competitions per jiang2024scaling [A].
* **Congestion-aware guidance:** traffic-flow optimisation (chen2024traffic) and online guidance graphs (zang2025ggo).
* **Execution-aware lifelong planning:** zhang2025concurrent, zhang2026ppss, zhuang2025rlmapf.
* **Decentralised lifelong learning:** PRIMAL2, Follower, MATS-LP, SRMT, SILLM (jiang2025tenthousand).

**[I]** Lifelong benchmarks are where decentralised learned methods are most often compared with centralised search. The abstract of
jiang2025tenthousand [A] states it is "still challenging" for learned methods to match the best search-based algorithms.

## D. Dynamic MAPF and online replanning

"Dynamic" is used in at least four different senses **[I]**:

1. **New goals arriving:** lifelong MAPF (C).
2. **Agents or obstacles appearing, disappearing or moving, known to the planner when they happen:** bogatarkan2025dmapf, using multi-shot ASP.
3. **Uncontrolled moving agents whose future is unknown:**
   * strawn2025cpsolver (prediction + conformal regions + centralized ECBS; preprint; guarantee stated for one-shot missions, and
     uncontrollable agents assumed not influenced by controlled agents [FT]);
   * dogru2025dpomapf (DPO-MAPF, partially observable unpredictable obstacles);
   * liu2020mapper (mixed dynamic environments, RL).
4. **Execution deviations, where the plan must be repaired online:** real-time LaCAM (liang2025rtlacam), planning failures
   (morag2023failures), re-ordering (berndt2023reorder, feng2024ses).

**[I], qualified after the counter-evidence search (S3).** Sense 3 seemed the least populated cell in the first-pass corpus. The
targeted search found further grid or graph work that combines prediction of non-communicable moving obstacles with MAPF: an intent-aware
risk field with a Transformer predictor and calibrated uncertainty (Qiu et al., 2026), and MA-DyRoLT (2026), which uses an auxiliary
pedestrian-prediction module [both A]. The cell is therefore populated, mostly by 2025–2026 papers from venues outside the core MAPF
conferences. strawn2025cpsolver remains the only one found with a stated statistical safety guarantee, and it is centralised [FT].

## E. Predictive multi-agent navigation

* **Communication-free decentralised MPC with learned predictions of neighbours:** zhu2021interaction [FT] learns an interaction-aware RNN
  predictor from a centralised sequential MPC. It reports performance comparable to that planner without communication, and assumes each
  robot observes the positions and velocities of all other robots and obstacles.
* **Prediction-aware objectives:** chivagil2025predictability [FT] adds a *predictability* term (free energy reduced to a KL between
  plan and prediction) so that agents become easier for others to predict. It assumes agents can approximate each other's expectations,
  "often implying a shared prediction model".
* **Conformal safety wrappers for single robots or decentralised control among predicted agents:**
  lindemann2023conformal [FT: single controlled agent; multi-agent handling listed as future work], dixit2023adaptive, muthali2023reach,
  lekeufack2024cdt, huriot2025conformaldec [A].
* **Forecast occupancy maps for MAV planning:** wu2024sogm [A].

**[I]** These works are continuous-space and mostly local (MPC or CBF, short horizon). How they would transfer to discrete, long-horizon,
congested grid MAPF is largely unstudied; strawn2025cpsolver is the exception found.

## F. Intention and trajectory prediction

* **Forecasting models from vision and autonomous driving:** Trajectron++, AgentFormer, MTR++ and the survey rudenko2020survey.
* **Intent features in learned MAPF:**
  * PRIMAL2 feeds shortest-path forecasts of other agents [R][FT];
  * MAPF-GPT feeds neighbours' goal-greedy moves [R][FT];
  * MATS-LP simulates neighbours with a learned policy and their true goals [R][FT: stated as an explicit assumption];
  * ALPHA, MAPF-World, Decentralized Master-Mind and Forecast-MAPF predict neighbours' short-term actions or intents [A].
* **Destination uncertainty:** nebel2019implicit [A] analyses implicitly coordinated MAPF when destinations are *not* common knowledge.

**[I]** In the grid-MAPF learning work inspected, "intent" is mostly derived from *known* goals. Prediction under genuinely unknown goals
and an unknown policy has an established theoretical framing (nebel2019implicit) but appears rarely in scalable algorithms.

## G. Robust and uncertainty-aware MAPF and execution

* **Plan-time robustness:**
  * k-robust plans (atzmon2020robust);
  * interval-bounded durations with complete and optimal planners (shahar2021safe);
  * delay probabilities (ma2017delay);
  * contingent plans (nekvinda2021contingent).
* **Execution-time robustness:**
  * action dependency graphs (honig2019adg);
  * switchable and bidirectional temporal plan graphs (berndt2023reorder, su2024btpg, feng2024ses);
  * feasibility checks for conflict- and deadlock-free execution (liu2024execution);
  * time-independent planning (okumura2021timeindep).
* **Probabilistic safety around predicted agents:** the conformal line (E) and strawn2025cpsolver.
* **Communication-delay robustness:**
  * RMADER [FT]: safety requires a known bound on the maximum delay; complete drops are not handled.
  * DREAM [FT]: delays, drops and re-orderings, via separating-hyperplane trajectories.
  * senbaslar2022async, ballotta2025commdelay [A].

**[I]** Robust *execution* of a given MAPF plan under delays is well studied and mature, with ADG/TPG and many follow-ups. Robustness to
*other agents' unpredictable behaviour* (as opposed to one's own delays) is much less developed in discrete MAPF.

## H. Learning-based coordination

* **RL + IL in grids:** PRIMAL → PRIMAL2 → SCRIMP / ALPHA; DHC → DCC; SACHA.
* **Hybrid search + learning:** Follower, MATS-LP, "When to Switch", LNS2+RL, CS-PIBT shielding.
* **Large-scale imitation:** MAPF-GPT, SILLM.
* **Memory and world models:** SRMT, MAPF-World.
* **Benchmark:** POGEMA.

**[I]** The trend from 2023 to 2026 is away from pure RL, towards imitation of strong centralised solvers plus a search-based or shielding
component. veerapaneni2025worksmarter's *title* states that simple IL with CS-PIBT outperforms large-scale IL [MD: title only; the
claim and its conditions were not verified in the paper].

## I. Communication-aware and communication-free coordination

* **Learned message passing:** DHC, DCC, GNN/MAGAT, PICO, SRMT, local communication learning.
  The inspected repositories model communication as instantaneous and lossless [R].
* **Communication as a constraint:** team connectivity (bui2026teamconnected); exact algorithms on tree-like graphs (fioravantes2026commtree);
  intermittent connectivity in exploration (saboia2022achord).
* **Communication imperfections in continuous planning:** delay (RMADER [FT], ballotta2025commdelay [A]); drops and reordering
  (senbaslar2022async [A], DREAM [FT]); periodic communication in discrete robust execution (atzmon2020robust [FT]);
  networkless operation (RLSS, MC-Swarm).
* **Communication-free coordination via prediction:** zhu2021interaction, chivagil2025predictability, nebel2019implicit.

**[I], corrected after the counter-evidence search (`data/counter_evidence_searches.md`, S2).** An earlier version of this sentence said
communication failures "have not been found studied for learned decentralised MAPF policies". That is **wrong**:

* DHC-R (Savinov et al., 2023, LNCS) evaluates DHC under complete packet loss and trains for robustness to it [A].
* HiRiSC (2026) reports packet loss up to 20% [A].
* A 2026 arXiv preprint studies lifelong MAPF over unreliable wireless links [A].

The corrected statement: communication failures are studied in the execution-robustness line [FT: atzmon2020robust] and in a small but
growing set of learned-MAPF papers. They are not yet standard evaluation conditions in the main learned-MAPF benchmarks inspected [R].

---

## Cross-category matrix (selected papers)

Columns: **Dec** = decentralised execution · **PO** = partial observability · **Pred** = predicts others · **Unc** = handles execution or
prediction uncertainty · **Comm** = models communication (✓ = perfect, ⚠ = imperfect) · **Dyn** = uncontrolled dynamic obstacles ·
**DL** = explicit deadlock treatment.

The source of each cell is marked: [FT] full text (second pass), [A] abstract, [R] repository. "?" means undetermined. "NV" means not
found in the full-text extraction; this does not prove absence.

| Key | Dec | PO | Pred | Unc | Comm | Dyn | DL |
|---|---|---|---|---|---|---|---|
| li2021rhcr | – | – | – | – | – | – | ? |
| okumura2022pibt / jiang2026mdpibt | – | – | – | – | – | – | ? (PIBT reachability property; see okumura2022pibt) |
| damani2021primal2 | ✓ [FT] | ✓ 11×11 [FT] | single-agent A* forecast from goals [FT, R] | – | none (local goal sharing implied) [FT] | – | corridor conventions, no guarantee [FT] |
| ma2021dcc | ✓ [FT] | ✓ 9×9 [FT] | – | – | ✓ perfect [R]; imperfection NV [FT] | – | NV |
| skrynnik2024follower | ✓ [FT] | ✓ [FT] | – (occupancy history [FT, R]) | – | none [FT, R] | – | congestion cost, no guarantee [FT] |
| skrynnik2024matslp | ✓ [FT] | ✓ 11×11 [FT] | policy rollouts with visible agents' goals (stated assumption) [FT, R] | – (deterministic actions assumed) [FT] | none [FT] | – | NV |
| andreychuk2025mapfgpt | ✓ [FT] | ✓ 11×11 [FT] | goal-greedy feature [FT, R] | – | none [FT] | – | NV |
| atzmon2020robust | partly (execution policies) [FT] | – | – | ✓ k delays [FT] | ⚠ periodic / delayed [FT] | – | NV |
| shahar2021safe | – (central) [FT] | – | – | ✓ time intervals [FT] | sensing-only or seamless variants [FT] | – | NV |
| honig2019adg | execution ✓ [FT] | – | – | ✓ delays, dynamic limits [FT] | action-completion messages [FT] | one random obstacle tested [FT] | ADG cycles avoidable at plan time; liveness under well-formed infrastructure [FT] |
| strawn2025cpsolver | – (central ECBS) [FT] | dynamic agents observed every H steps [FT] | ✓ learned + conformal [FT] | ✓ statistical (one-shot) [FT] | n/a (central) | ✓ (not influenced by controlled agents) [FT] | NV |
| zhu2021interaction | ✓ [FT] | – (full state of all robots and obstacles assumed) [FT] | ✓ RNN [FT] | – | none [FT] | ✓ constant velocity [FT] | NV |
| chivagil2025predictability | ✓ [FT] | ? | ✓ shared prediction model assumed [FT] | chance constraints [FT] | none [FT] | human drivers (Waymo data) [FT] | NV |
| kondo2024rmader | ✓ [FT] | – | obstacle trajectories given in sim [R]; paper NV | – | ⚠ bounded delay, no drops [FT] | ✓ [FT] | NV |
| grover2023deadlock | ✓ [FT] | – | – | – | ? | – | ✓ analysis + provable resolution, shown for N ≤ 3 [FT] |
| senbaslar2024dream | ✓ [FT] | onboard sensing [FT] | interactive obstacle models [FT] | ✓ probabilistic [FT] | ⚠ delays, drops, reordering [FT] | ✓ interactive [FT] | longer horizon, no guarantee found [FT] |

**Empty or thin cells [I]:** among the papers in this matrix, none combines all four of decentralised execution, prediction of
uncontrolled or unknown-goal agents, an explicit uncertainty or safety guarantee, and imperfect communication. The counter-evidence searches
(`data/counter_evidence_searches.md`) found 2025–2026 work covering pairs or triples of these properties (abstract level only). Whether the
full combination is a real gap or an artefact of the incomplete corpus is discussed in
[`preliminary_research_gaps.md`](preliminary_research_gaps.md).
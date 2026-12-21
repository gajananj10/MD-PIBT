# Preliminary research-gap analysis

**Status: preliminary.**
- No novelty is claimed. A gap here means: in the corpus examined (87 catalogued papers, 15 full texts, 17 repositories, and 4
  counter-evidence searches), I did not find work that closes the question. It does **not** mean no such work exists.
- Each gap was checked against a targeted search for contradicting papers. Those searches are recorded in
  [`data/counter_evidence_searches.md`](data/counter_evidence_searches.md) (results are **Abstract verified** only).

**Claim classes:** FT = Full-text verified, AB = Abstract verified, MD = Metadata only, RV = Repository verified, NV = Not verified,
[I] = my interpretation. Definitions are in [README.md](README.md#claim-classification).

**Format.** Each gap has five parts, following Task 5:
1. papers addressing it;
2. what they achieve;
3. what remains unresolved;
4. contradicting evidence;
5. assessment.

**Assessment scale [I]:**
- **Well studied:** a stand-alone contribution would be hard to justify.
- **Active:** recent work exists; a contribution needs a precise differentiator.
- **Potentially interesting:** a specific sub-question appears open in the corpus. It still needs a systematic search before any claim.

---

## Gap 1. Decentralized prediction under partial observability

1. **Papers addressing it**
   - PRIMAL2 (FT)
   - MATS-LP (FT)
   - MAPF-GPT (FT)
   - When to Switch (skrynnik2023switch, AB)
   - ALPHA (AB)
   - MAPF-World (AB)
   - Decentralized Master-Mind (AB)
   - Zhu et al. 2021 (FT)
   - nebel2019implicit (AB)
   - VIPER (AB, continuous MARL)
2. **What they achieve**
   - PRIMAL2 forecasts neighbours' next 3 cells with single-agent A* toward their goals (FT).
   - MATS-LP simulates visible neighbours inside its search using a learned policy, under the stated assumption that their goals are known (FT).
   - MAPF-GPT encodes each visible neighbour's goal, its last 5 actions and its goal-greedy action (FT).
   - MAPF-GPT reports a **noGoal ablation**, i.e. it measures how performance changes without goal information (FT). The numeric result
     was not extracted (NV).
   - Zhu et al. learn interaction-aware trajectory prediction without communication, but assume full state observation of all robots (FT).
   - When to Switch explicitly assumes agents "do not share knowledge on their goals, intended actions" (AB).
3. **What remains unresolved [I]**
   - In the inspected grid learners, "partial observability" is spatial (an 11×11 or 9×9 window). Neighbour intent is mostly derived from
     **known goals** (FT for PRIMAL2, MATS-LP and MAPF-GPT).
   - I found no work that reports, for a decentralized grid-MAPF method, the **accuracy** of its implicit or explicit neighbour prediction
     under unknown goals, and how that accuracy relates to collisions, deadlocks or throughput.
   - The MAPF-GPT noGoal ablation is the closest evidence and should be read first.
4. **Contradicting evidence**
   - When to Switch (AB) operates without shared goals.
   - MAPF-World (AB) predicts neighbours' action intentions.
   - VIPER (AB) infers goals from value functions.
   - So *prediction without known goals* exists. What I did not find is a **systematic evaluation of the information assumption**.
5. **Assessment: Active / potentially interesting as an evaluation question.** The question would be how much of decentralized learned
   MAPF performance depends on privileged neighbour-goal information. The algorithmic space is being populated (2023–2026). Risk: the
   MAPF-GPT noGoal ablation, or other papers' appendices, may already answer it. **Next check:** read that ablation table and the full
   texts of When to Switch and MAPF-World.

## Gap 2. Coordination using uncertain future trajectories

1. **Papers addressing it**
   - Strawn et al. 2025, CP-Solver (FT, preprint)
   - Lindemann et al. 2023 (FT)
   - Chiva Gil et al. 2025 (FT)
   - DREAM (FT)
   - Zhu et al. 2021 (FT)
   - Qiu et al. 2026 (AB)
   - dixit2023adaptive, huriot2025conformaldec, muthali2023reach, lekeufack2024cdt (AB)
2. **What they achieve**
   - CP-Solver gives a probability ≥ 1−δ of no collision with uncontrollable agents for one-shot missions. It is a **centralized** ECBS
     (FT).
   - Lindemann gives probabilistic safety for **one** controlled system (FT).
   - DREAM minimises collision probabilities in a decentralized way, with interactive obstacle models (FT).
   - Chiva Gil makes agents more predictable, assuming "a shared prediction model" (FT).
3. **What remains unresolved [I]**
   - Both conformal-prediction papers make the predicted agents' behaviour **independent of the planner**:
     - Lindemann, Assumption 1 (FT);
     - Strawn: "uncontrollable agents are given the right of way and are not influenced by controlled agents" (FT).
   - In decentralized MAPF, the "others" are mostly **other controlled agents** that react to the ego agent. The calibration assumption is
     therefore not met by construction (my reading).
   - Lindemann lists handling "an arbitrary number of agents" as future work (FT).
   - I found no work in the corpus that provides calibrated, decentralized, multi-agent prediction regions for **mutually reactive** agents
     on graphs.
4. **Contradicting evidence**
   - The abstract of huriot2025conformaldec (catalogued, AB) suggests decentralized conformal control. Its full text was **not read**, and
     it may address mutual interaction. **Must be read before any claim.**
   - dixit2023adaptive (adaptive CP) relaxes exchangeability over time (AB). That is not mutual reactivity, but it is related.
5. **Assessment: Potentially interesting, but with a high prior-work risk** from the conformal-control community (robotics and control
   venues), which this corpus covers only partly. **Next check:** full texts of huriot2025conformaldec, dixit2023adaptive and
   muthali2023reach, plus a targeted search on "interactive conformal prediction multi-agent".

## Gap 3. Robust conflict resolution under prediction errors

1. **Papers addressing it**
   - Atzmon 2020, k-robust (FT)
   - Shahar 2021, time intervals (FT)
   - Hönig 2019, ADG (FT)
   - CP-Solver (FT)
   - ma2017delay (AB)
   - WinkTPG (AB)
   - CS-PIBT shielding (veerapaneni2024improving and veerapaneni2025worksmarter, AB)
   - HiRiSC (AB)
2. **What they achieve**
   - Deterministic safety under bounded **own-agent** timing deviations: k delays (Atzmon) or edge-time intervals (Shahar), with complete
     and optimal centralized solvers (FT).
   - Precedence-based execution that is safe for arbitrary dynamic limits (Hönig, FT).
   - Statistical safety around **uncontrolled** agents (CP-Solver, FT).
3. **What remains unresolved [I]**
   - These robustness notions concern either one's own execution deviations (k-robust, MAPF-TU, ADG) or non-reactive uncontrolled agents
     (CP-Solver).
   - In the learned decentralized grid methods inspected, the environment resolves conflicts (FT for Follower; RV for POGEMA, DHC/DCC
     and PRIMAL2). There is no policy-level conflict-resolution guarantee (MAPF-GPT: "lacks theoretical guarantees", FT).
   - Shielding approaches (CS-PIBT, HiRiSC) are the closest bridge, known here only at abstract level.
   - Open sub-question: a decentralized one-step conflict-resolution rule (PIBT-like) whose safety margin is derived from **measured
     prediction error** of neighbours' moves. I did not find this in the corpus.
4. **Contradicting evidence**
   - HiRiSC (AB) combines a "constant-time shield, priority inheritance with backtracking-based local arbitration" with congestion
     prediction. It could be close; its full text was not read.
   - The CS-PIBT papers (AB) shield learned policies with PIBT.
5. **Assessment: Active.** A contribution would need to differ clearly from CS-PIBT shielding, HiRiSC and k-robust planning. This gap is
   closest to the MD-PIBT background of this project, but it is **not** established as open. **Next check:** full texts of
   veerapaneni2024improving, veerapaneni2025worksmarter and HiRiSC.

## Gap 4. Communication failures and delays

1. **Papers addressing it**
   - RMADER (FT)
   - DREAM (FT)
   - Atzmon 2020 (FT)
   - Shahar 2021 (FT; "seamless" communication variant)
   - ma2017delay (AB)
   - senbaslar2022async, ballotta2025commdelay (AB)
   - DHC-R, HiRiSC, Cao et al. 2026, AgentComm-Bench, Decoupled Delay Compensation (AB)
2. **What they achieve**
   - RMADER guarantees collision-freedom under a **known maximum delay** but "does not handle complete communication drops" (FT).
   - DREAM handles delays, drops and reorderings through separating-hyperplane trajectories, with no deterministic guarantee found (FT/NV).
   - Atzmon gives robust execution policies when agents communicate only every few steps (FT).
   - DHC-R shows that a learned grid-MAPF communication policy degrades under complete packet loss, and trains it for robustness (AB).
3. **What remains unresolved [I]**
   - DCC's code models communication as ideal (RV), and its paper does not discuss imperfections (NV in extraction).
   - Recent learned-MAPF robustness work (DHC-R, HiRiSC) is empirical (AB).
   - I did not find, in the corpus, a decentralized **grid** method combining learned coordination with a **guarantee** that degrades
     gracefully as communication fails (RMADER-style guarantees exist only for continuous trajectory sharing).
4. **Contradicting evidence**
   - Substantial. My first-pass statement that this had "not been found studied for learned decentralised MAPF" was **wrong** and has
     been corrected in `literature_map.md` (S2 hits).
5. **Assessment: Active.** Empirical robustness of learned MAPF to packet loss has begun to be studied. Guarantee-oriented work exists
   for continuous planning and for classical execution. The remaining space is narrower than it first appeared.

## Gap 5. Dynamic obstacles and continuous replanning

1. **Papers addressing it**
   - CP-Solver (FT)
   - Hönig 2019, one randomly appearing obstacle (FT)
   - RMADER, DREAM, Zhu (FT; continuous)
   - dogru2025dpomapf, bogatarkan2025dmapf, liu2020mapper (AB)
   - Qiu et al. 2026, MA-DyRoLT 2026, Park et al. 2026 Sensors, park2025goalconv (AB)
   - lifelong replanning: RHCR (MD/RV), liang2025rtlacam, morag2023failures (AB)
2. **What they achieve**
   - Continuous planners handle dynamic obstacles with known (RMADER sim, RV), constant-velocity (Zhu, FT) or interactive probabilistic
     (DREAM, FT) models.
   - Grid-MAPF work with uncontrolled agents exists: centralized with statistical guarantees (CP-Solver), and several 2025–2026 learned or
     heuristic methods (AB).
3. **What remains unresolved [I]**
   - The learned grid-MAPF benchmarks inspected (POGEMA-based: Follower, MATS-LP, MAPF-GPT) contain **no uncontrolled dynamic obstacles**
     (RV; FT for the experiment descriptions).
   - Park et al. (2025 IJRR, AB) guarantee goal convergence only "if there is no dynamic obstacle".
   - A common benchmark for decentralized lifelong MAPF with uncontrolled, partially observed moving agents was not found.
4. **Contradicting evidence**
   - S3 found several 2026 papers in this space (AB). The area is moving quickly, and venue coverage outside the core MAPF and robotics
     venues is incomplete.
5. **Assessment: Active (rapidly populating).** A benchmark or evaluation contribution may be more defensible than a method claim.
   Not verified.

## Gap 6. Deadlock recovery and congestion

1. **Papers addressing it**
   - Grover 2023 (FT)
   - PRIMAL2 corridor conventions (FT)
   - Follower congestion cost (FT)
   - chen2024deadlockmpc, park2025goalconv, lee2025mcswarm, liu2024execution (AB)
   - S4 hits: PRISM, Maoudj et al., Dergachev et al., Wang et al. hybrid RL-MAPF, Teli et al. 2026, Ye et al. 2025, CBF deadlock papers (AB)
   - PIBT-family reachability properties (okumura2022pibt, MD)
2. **What they achieve**
   - Continuous control has formal deadlock characterisation and provable resolution. Grover's resolution is shown for N ≤ 3, and he
     reports that the complexity grows "approximately exponentially" in N (FT).
   - Chen 2024 (AB): "no stable deadlocks can exist under minor conditions".
   - Decentralized grid methods with deadlock avoidance or repair exist (PRISM claims a proof, AB).
   - Teli et al. (AB) analyse deadlocks around a decentralized learned lifelong policy and report that local repair fails in a dispersed
     regime.
3. **What remains unresolved [I]**
   - The learned grid methods inspected treat deadlock heuristically, without recovery guarantees (FT for PRIMAL2 and Follower; NV for
     MATS-LP and MAPF-GPT).
   - Whether deadlock-freedom arguments for rule-based decentralized methods carry over when actions come from a learned policy with
     prediction errors is not answered in the corpus.
4. **Contradicting evidence:** extensive (S4).
5. **Assessment: Well studied** as a stand-alone topic. It is better treated as a required property or evaluation metric of any method
   from gaps 2–5 than as a gap in itself.

## Gap 7. Scalability and computational complexity

1. **Papers addressing it**
   - MAPF-GPT, Follower and PRIMAL2 (FT; up to 2,048 agents stated for PRIMAL2)
   - jiang2025tenthousand (AB)
   - Decentralized Master-Mind ("over one million simultaneously acting agents", AB)
   - LaCAM and PIBT family (MD/AB)
   - DCC's selection cost, stated as O(n×p) (FT)
   - Hönig ADG construction, O(R²T²) (FT)
   - Grover's exponential growth in deadlock configurations (FT)
2. **What they achieve**
   - Throughput-oriented methods scale to thousands or more agents.
3. **What remains unresolved [I]**
   - Methods that carry a safety guarantee in the corpus are centralized search-based (CP-Solver: ECBS; Atzmon and Shahar: CBS/A*-based)
     or demonstrated at small N (Grover: N ≤ 3).
   - The cost of **guarantee-carrying, decentralized** coordination as N and density grow is not characterised in the corpus.
4. **Contradicting evidence**
   - Decentralized guarantee-carrying methods with scaling evidence exist in continuous planning (RMADER: 10 agents in simulation, FT;
     DLSC and goal-convergence planners, AB) and in grid robust execution (Ye et al. 2025, AB).
5. **Assessment: Well studied for throughput; active for guarantee-carrying methods.** Probably not a gap on its own; it is a dimension of
   evaluation for gaps 2–4.

---

## Summary ranking [I]

**Ranking by how open each sub-question appears in this corpus.** This is not a novelty claim.

| Rank | Candidate | Assessment | Main prior-work risk |
|---|---|---|---|
| 1 | **G2:** calibrated uncertainty for predictions of **mutually reactive** agents in decentralized graph coordination (the CP independence assumption) | Potentially interesting | Conformal-control literature (huriot2025conformaldec, dixit2023adaptive) not read in full |
| 2 | **G1:** dependence of decentralized learned MAPF on privileged neighbour-goal information, and prediction under unknown goals | Active; interesting as an evaluation question | MAPF-GPT noGoal ablation; When to Switch; MAPF-World |
| 3 | **G3:** decentralized discrete conflict resolution with margins from measured prediction error (k-robust, but for others' behaviour) | Active | CS-PIBT shielding, HiRiSC, k-robust / MAPF-TU |
| 4 | **G5:** lifelong decentralized grid MAPF with uncontrolled, partially observed moving agents (benchmark and evaluation) | Active, populating quickly | 2025–2026 papers outside core venues (S3) |
| 5 | **G4:** graceful degradation with guarantees for learned or decentralized grid coordination under communication loss | Active | DHC-R, HiRiSC, RMADER/DREAM (continuous), Atzmon |
| – | G6 deadlock; G7 scalability | Well studied as stand-alone gaps | — |

**Where these gaps overlap [I].** Gaps 1–3 share one question that this reconnaissance repeatedly surfaced: *what a decentralized agent can
assume about its neighbours' future moves, and how errors in that assumption propagate to conflict resolution and safety*. The full texts
show that existing answers either assume goal knowledge (FT: MATS-LP, MAPF-GPT, PRIMAL2), assume non-reactive others (FT: CP-Solver,
Lindemann), assume a shared model (FT: Chiva Gil) or delegate safety to the environment (FT: Follower). This observation organises further
reading. It is not a research claim.

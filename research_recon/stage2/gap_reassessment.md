# Stage 2: Reassessment of the five candidate research gaps

Gap numbering follows `../README.md` §3. Claim tags are as in `paper_verification.md` ([FT], [AB], [MD], [RV], [NV], [I]).

**No gap is called novel.** "Potentially open" means only that the papers and searches listed here did not cover it.

## Summary

| Gap | Stage 1 wording (short) | Stage 2 verdict |
|---|---|---|
| 1 | Calibrated uncertainty for predictions of mutually reactive agents | **Largely addressed as stated**, in continuous robotics: ≥ 5 papers from 2024–2026 explicitly target CP under agent reactivity. A **narrower residual question** for discrete, many-agent, decentralized grid MAPF appears unaddressed in what was read. |
| 2 | Dependence of decentralized learned MAPF on neighbour-goal information | **Weak.** Ablations in MAPF-GPT, MAPF-World and Work Smarter show little dependence. Only a deployment-mismatch evaluation question remains. |
| 3 | Decentralized discrete conflict resolution with margins from measured prediction error | **Partially addressed**: continuous decentralized (Huriot) and centralized grid (CP-Solver). The decentralized grid combination is unverified because HiRiSC's full text is unavailable. Overlaps strongly with Gap 1. |
| 4 | Lifelong decentralized grid MAPF with uncontrolled moving agents | **Partially addressed**: centralized grid methods exist, and decentralized learned methods with pedestrians are appearing. Mainly a **benchmark gap**, not a technical question. |
| 5 | Guarantee-carrying degradation under communication loss | **Partially addressed**: empirical (DHC-R, HiRiSC) and guaranteed only in continuous or classical settings. A narrow question about the message assumptions of PIBT-style shields remains unverified. |

---

## Gap 1: calibrated uncertainty when the predicted agents react to the controlled agent

### A. Supporting evidence (that something remains)

- **CP-Solver** (Strawn et al. 2025), the only grid-MAPF conformal method found, assumes uncontrollable agents are not influenced by controlled ones (Stage 1 [FT]). It is centralized ECBS.
- Learned decentralized MAPF methods that predict neighbours' intentions do so **without uncertainty quantification**:
  - MAPF-World predicts next-step neighbour action intentions by cross-entropy. Its prediction accuracy is 66–75% for action intentions, and lower for agents that fail [FT].
  - Forecast-MAPF predicts multi-step action sequences [AB]. Its code shares them without any calibration [RV].
- All interactive-CP papers found are **continuous-state** and evaluate **1–3 agents** [FT]:
  - Binny: 2 and 3 agents;
  - Mirzaeedodangeh: a single ego;
  - Huang: crowd simulation with one robot;
  - Wang: theory for one uncontrollable agent.
- Binny et al. report that in their 3-agent case, **where all agents use CP**, the iterative fixed point "is unstable" [FT]. This is the only evidence I found on simultaneous, symmetric calibration.
- The interactive-CP guarantees found are each one of the following:
  - **episodic**, needing rollouts or simulation under each candidate margin: Binny uses K = 250 per iteration; MA-ICP uses missions; Huang uses a human simulator; Mirzaeedodangeh uses episodes [FT];
  - **time-averaged**: ACP (Dixit) and CDT (Lekeufack, Huriot), which do not bound per-step collision probability [FT];
  - dependent on **Lipschitz or sensitivity constants** of the map from margin or policy to trajectory: Binny Assumptions 1 and 3; Mirzaeedodangeh's Lipschitz f_Y; MA-ICP's score-sensitivity bound κ [FT].

### B. Closest existing methods

1. Binny et al. 2025: iterative CP under "endogenous distribution shift" [FT].
2. Mirzaeedodangeh et al. 2026: adversarially robust CP across policy updates; per-episode guarantee [FT].
3. Cherenson & Panagou 2026 (MA-ICP): distributed multi-robot CP with within-mission dependence and shift bounds after margin updates [FT].
4. Huang et al. 2025 (ICP): CP on simulator data conditioned on the robot plan [FT].
5. Dixit et al. 2023 (ACP; D(x) may depend on the ego) and Lekeufack et al. 2024 / Huriot & Sibai 2025 (CDT; any-sequence average-risk bounds) [FT].
6. Kuipers et al. 2024 (MA-COPP) [AB]; Wang et al. 2026 [FT].
7. In grid MAPF: Strawn et al. CP-Solver (non-reactive uncontrollables, centralized).

### C. Counter-evidence

**Strong.** The Stage 1 statement "Conformal guarantees in the papers read assume non-reactive others" was true of the two papers read then (Lindemann 2023, Strawn 2025). It is **not true of the field**:

- Binny et al. state the exact problem: "as uncertainty-aware agents change their behavior … the surrounding agents respond to this change" [FT].
- Mirzaeedodangeh et al. state: "CP's assumption on data exchangeability is violated in interactive settings due to a circular dependency" [FT].
- MA-ICP addresses "dependence among robots, distributed calibration, and the distribution shift induced when calibrated uncertainty bounds modify the closed-loop system" [FT].
- Online, adversarial CP (ACP; CDT and Huriot) needs **no exchangeability at all**. Their long-run guarantees hold for any data sequence, reactive or not [FT].

So "CP breaks when others react" is **not an open problem in general**.

### D. Exact unresolved technical issue (candidate)

This is my interpretation from the papers read [I]; it needs verification under F.

In **discrete, decentralized, many-agent grid MAPF** (POGEMA or MovingAI-style), consider all agents running the *same* learned predictor and a calibrated safety margin, deployed **online, without episodic recalibration rollouts**. The papers read do not supply an approach that gives **all** of the following:

1. **Simultaneous, symmetric adaptation.** Every agent is both predictor and predicted. Binny's 3-agent evidence suggests instability, and no theory covers N ≫ 3.
2. **Discrete sensitivity.** The map from a margin (e.g. cells or timesteps reserved) to the resulting joint trajectory is discontinuous on a grid: priority or path switches. So the Lipschitz and Wasserstein assumptions (Binny), Lipschitz dynamics (Mirzaeedodangeh) and score-sensitivity bounds (MA-ICP) have no obvious discrete analogue. Whether existing robust-CP results (e.g. Lévy–Prokhorov-robust CP, cited by Binny) apply directly: [NV].
3. **Per-step safety in a setting where one collision is failure,** rather than a time-averaged loss (ACP, CDT, Huriot).
4. **Interaction with liveness.** Larger margins in dense grids may cause deadlock. Huriot reports QP infeasibility at larger learning rates, a continuous analogue [FT]. No paper read relates a calibrated margin to completeness or deadlock in grid MAPF.

### E. Status

**Partially addressed.** The general problem is addressed for continuous, few-agent, episodic settings. The discrete, many-agent, online, symmetric version is **potentially open**, but narrow, and is assessed only from the papers listed.

### F. Further literature verification required

- **Full texts** of MA-COPP (Kuipers 2024), Muthali et al. 2023, and Yu et al. 2025.
- **References** that Binny and MA-ICP cite as directly related: MA-ICP refs [22], [23], [26] ("AdaptNC"); Aolaritei et al. 2025 (Lévy–Prokhorov-robust CP).
- **Statistics literature:** performative prediction and decision-dependent distributions (Perdomo et al.); CP under feedback covariate shift (Fannjiang et al.). Do these give discrete-decision results?
- **Forward citations** of Binny 2025 and Mirzaeedodangeh 2026 (not possible with the tools used; needs Semantic Scholar or Google Scholar).
- **Game-theoretic or multi-player CP planning** (e.g. CP in dynamic games): not searched yet.
- **CP-Solver's lifelong variant:** does it discuss reactive uncontrollables? Re-read the Stage 1 PDF section.

---

## Gap 2: dependence of decentralized learned MAPF on neighbour-goal information

### A. Supporting evidence

Several state-of-the-art learned policies **do** consume neighbour goals:

- MAPF-World tokens include each neighbour's relative goal displacement and goal-position encodings [FT].
- Forecast-MAPF inference reads the exact `global_target_xy` of neighbours [RV].
- CS-PIBT's π_s inputs the BD heatmaps of the 4 nearest agents [FT].
- MATS-LP assumes known goals of visible agents (Stage 1 [FT]).

### B. Closest existing methods

- When to Switch: "agents do not communicate and do not share knowledge on their goals" [AB].
- Follower (Stage 1).
- MAPF-GPT's noGoal ablation; MAPF-World's goal-token ablation; Work Smarter's goal-image test.

### C. Counter-evidence (strong)

- **MAPF-GPT-6M Table 1** [FT], success rate full → noGoal:

  | Map set | 6M | noGoal |
  |---|---|---|
  | Random | 97.6% | 95.7% |
  | Mazes | 74.6% | 71.6% |
  | Warehouse | 94.1% | 92.8% |
  | Cities-tiles | 82.0% | 88.4% |
  | Puzzles | 94.0% | 92.7% |

  - noGoal is "no goal information for all agents" [FT]. Whether this also removes the agent's *own* goal coordinates, with cost-to-go retained, is ambiguous in the text [NV].
- **MAPF-World:** "removing goal or action-history tokens preserves an average SR of 78%" [FT]. The full-model average for the same comparison is not stated in that sentence [NV].
- **Work Smarter:** a neighbour goal image "did not improve model performance" [FT].

### D. Exact unresolved issue

Retraining without goals costs little. **Test-time mismatch** is not studied in the papers read: policies trained *with* neighbour goals and deployed where those goals are stale, wrong or missing [I]. This is an evaluation question, not a method gap.

### E. Status

**Largely addressed / weak** as a research direction.

### F. Further verification

- MAPF-World Fig. 7 numerical values.
- Forecast-MAPF full text: ablations of the communicated information.
- Whether any POGEMA study perturbs neighbour information at test time.

---

## Gap 3: decentralized discrete conflict resolution with margins from measured prediction error

### A. Supporting evidence

- CS-PIBT and Work Smarter shield **1-step** proposals with PIBT. Neither has any notion of prediction error or margin [FT].
- MAPF-World and Forecast-MAPF predict intentions but describe no margin or shield in the text read [FT / AB].
- k-robust MAPF (Atzmon 2020) derives margins from a **delay count k**, not from a measured prediction-error distribution (Stage 1 [FT]).

### B. Closest existing methods

- **Huriot & Sibai 2025:** decentralized, no communication; the safety-constraint margin λ is adapted from **observed prediction errors**. This is continuous CBF-QP, with an average-loss bound only [FT].
- **CP-Solver:** grid, CP-derived margins, **centralized** ECBS (Stage 1 [FT]).
- **HiRiSC:** shield + priority inheritance with backtracking + TE-A* repair, plus congestion-risk shaping [AB only].
- Zhuang et al. 2025 RA-L (robust lifelong MAPF with a "conflict prediction oracle" and decentralized execution) [AB]; LYCO 2026 ("estimated next positions of higher-priority neighboring agents") [AB].
- k-robust MAPF and MAPF-TU (Stage 1).

### C. Counter-evidence

- The *idea* of margins adapted from measured prediction error is established in continuous decentralized control (Huriot, CDT, ACP) [FT].
- In grid MAPF it is established centrally (CP-Solver).
- HiRiSC may implement something close in decentralized grid MAPF; this **cannot be excluded** from its abstract.

### D. Exact unresolved issue (candidate) [I]

- **Discrete margins inside a PIBT-like shield.** These would be extra reserved cells or timesteps around predicted neighbour moves, sized from calibrated prediction error.
- The papers read do not analyse how such margins affect what PIBT-style shielding guarantees. PIBT's known properties come from Okumura et al.; their exact preconditions were not re-verified in Stage 2.
- Technically this is the **mechanism-level counterpart of Gap 1**, and should be treated jointly with it.

### E. Status

**Partially addressed**; the decentralized grid version is **unverified** (HiRiSC full text is missing).

### F. Further verification

- **HiRiSC full text** (needs institutional access, or a request to the authors via the user).
- Full texts of Zhuang et al. 2025 and LYCO.
- Okumura et al. PIBT (AIJ 2022): the exact reachability and decentralization statements and their conditions.
- A search for "robust PIBT", "k-robust PIBT" and "causal PIBT" variants.

---

## Gap 4: lifelong decentralized grid MAPF with uncontrolled, partially observed moving agents

### A. Supporting evidence

No uncontrolled agents appear in any of these [RV / FT]:

- the POGEMA configs inspected (Forecast-MAPF `eval_configs`; When to Switch POMAPF config);
- MAPF-World's benchmark description;
- Stage 1 (Follower, MAPF-GPT).

### B. Closest existing methods

- CP-Solver: lifelong via receding horizon; centralized.
- FA-MAPF (Heuer et al., ICRA 2026): learned motion patterns of uncontrollable agents in **centralized** MAPF; recorded human trajectories [AB].
- MA-DyRoLT and Qiu 2026 (Stage 1; decentralized, with pedestrian prediction) [AB].
- Park et al. 2026 [AB]; Zhuang et al. 2025 [AB].

### C. Counter-evidence

The area is populated and growing (2025–2026), including decentralized learned variants with pedestrians [AB].

### D. Exact unresolved issue

Mainly the **absence of a standard benchmark protocol** (uncontrolled-agent models inside POGEMA-like lifelong grids). No technical question is identified by itself [I].

### E. Status

**Partially addressed.** It is useful as an *evaluation setting* for Gap 1/3, not as a stand-alone gap.

### F. Further verification

- Full texts of FA-MAPF, MA-DyRoLT and Qiu 2026.
- Whether POGEMA or a successor already supports non-learning "background" agents. Check the latest POGEMA repository.

---

## Gap 5: guarantee-carrying degradation under communication loss

### A. Supporting evidence

- **DHC-R** evaluates only **complete** message loss, and is empirical [FT-thesis]. Its training dropout switches off the whole communication block per step for all agents [RV].
- **HiRiSC** reports empirical stability up to 20% packet loss [AB].
- **Forecast-MAPF** code passes neighbour messages instantly and losslessly [RV].
- **CS-PIBT** claims decentralization because "only colliding agents need to coordinate". The paper specifies **no message model** and does not discuss loss or delay [FT].

### B. Closest existing methods

- Atzmon et al. 2020: robust execution policies with delayed communication; classical plans (Stage 1 [FT]).
- RMADER (bounded delay, no drops) and DREAM (delays, drops, reordering; probabilistic), both continuous (Stage 1 [FT]).
- DHC-R, HiRiSC (learned, empirical).
- Cao et al. 2026 (fallback policy on link loss) [AB].

### C. Counter-evidence

- Guarantee-carrying treatments exist for classical plan execution and for continuous trajectory planning.
- Empirical treatments exist for learned grid MAPF.

### D. Exact unresolved issue (candidate) [I]

- **The question.** What collision-freedom and liveness properties a **PIBT-style shield** keeps under message loss or delay between the colliding agents it coordinates. The CS-PIBT papers do not address it [FT: not stated].
- **What must be checked first.** Whether Okumura et al.'s decentralized PIBT analysis already covers it: not re-verified in Stage 2.

### E. Status

**Partially addressed.** The narrow shield question is **potentially open**, pending the PIBT check.

### F. Further verification

- Okumura et al. 2022 (PIBT, AIJ): the decentralized-implementation section and its communication assumptions.
- HiRiSC full text: its loss model.
- Cao et al. 2026 full text.
- AgentComm-Bench and Decoupled Delay Compensation (Stage 1 search S2) full texts.

---

## Recommendation: directions for deeper investigation (no algorithm design)

1. **Primary: Gaps 1 + 3 merged, narrowed.**
   - **The question:** calibrated prediction-error margins for *discrete, decentralized, many-agent* grid coordination, where every agent is both predictor and predicted. This includes:
     - the symmetric endogenous-shift problem;
     - discrete, non-Lipschitz sensitivity;
     - per-step rather than time-averaged safety;
     - the interaction of margins with PIBT-style shielding and liveness.
   - **Why:** it is where Stage 2 found the most specific *unaddressed* technical issue. Binny's reported fixed-point instability and the Lipschitz assumptions of Binny, Mirzaeedodangeh and MA-ICP are concrete anchors.
   - **Risk:**
     - (a) HiRiSC's full text may already cover the mechanism.
     - (b) The performative-prediction and decision-dependent-CP literature may already give discrete results.

   Both must be checked (Gap 1 F; Gap 3 F) **before** any design work.

2. **Secondary, contingent: Gap 5 narrowed** to the communication assumptions of PIBT-style shields used with learned policies. Pursue only if Okumura et al.'s decentralized PIBT analysis does not already settle it. It is smaller in scope and pairs naturally with direction 1, since both concern the shield layer.

**Not recommended** as primary directions:
- Gap 2: weak, given the ablation counter-evidence.
- Gap 4: an evaluation setting, not a technical gap. Use it as the testbed for direction 1.

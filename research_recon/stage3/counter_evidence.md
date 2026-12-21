# Stage 3 — Task 5: Counter-evidence

The aim of this file is to find work that **already addresses** the
candidate direction, or that makes it less interesting. It is deliberately
written against the direction.

## 0. Search coverage and its limits

| Method | Scope | Result |
|---|---|---|
| Consensus semantic search (Stage 3, 2 queries × 30 results). Search links are in `data/search_log.md`. | (C1) decentralized multi-robot collision avoidance where every robot uses conformal prediction of the others; (C2) grid MAPF with learned or probabilistic predictions of others and probabilistic guarantees | See §1–§2 |
| Consensus searches from Stage 1/2 | Interactive CP, reactive agents, PIBT shields, communication loss | See the Stage 2 logs |
| arXiv HTML search (arxiv.org/search) | Titles/abstracts for performative prediction, interactive CP, Okumura follow-ups, "online conformal shielding", "reflexivity" | Found P5, P9, P12, DLG, Fujitani |
| Crossref title queries | Venue/DOI resolution, plus serendipitous neighbours | Found the NAHS 2026 Stackelberg paper, ISRIMT 2026, the NeurIPS 2023 performative paper |
| **Forward citations** | **Not possible**. Semantic Scholar, OpenAlex, Google Scholar and doi.org are outside the network allowlist. Crossref returns counts only ("is-referenced-by-count"), not citing works, for most publishers. | **LIMITATION.** We could not enumerate papers citing Binny, MA-ICP, CP-Solver, Muthali or PIBT. Recent citing work (2026) is the most likely place for a direct competitor. This is the **largest residual risk** in this assessment. |

A missing exact keyword combination is **not** treated as evidence of a
gap anywhere in this file.

## 1. Evidence that the direction is already (partly) addressed

### 1.1 Mutual, distributed calibrated prediction among reactive agents

**MA-ICP** (Cherenson & Panagou, arXiv 2611.29037, Nov 2026) [FT]
- Distributed agents calibrate conformal predictors of one another while
  policies update.
- A score-sensitivity bound κ controls the endogenous shift.
- It gives calibration-conditional coverage per agent class.

**This addresses the core "agents predict one another and react" element
[own interpretation].** What it does not do (Stage 2 reading):
- grids;
- simultaneous discrete conflicts;
- system-wide all-pairs × horizon composition;
- progress or deadlock guarantees.

The paper is one month old. Follow-ups by the same group could close
these quickly.

### 1.2 Interactive/endogenous-shift CP

- **Binny & Dixit**, iterative CP to a fixed point [FT].
- **Mirzaeedodangeh et al.**, adversarially robust CP at L4DC 2026 [FT].
- **Huang et al.**, interaction-aware CP [FT].
- **Wang et al.**, NAHS 2026 [FT].

The "who moved my distribution" problem is therefore **established and
actively worked on**. Restating it on a grid is not novel by itself.

### 1.3 Grid MAPF with statistical safety guarantees

**CP-Solver** (Strawn, …, Koenig, Lindemann 2025) [FT]
- Grid MAPF.
- Learned predictor plus CP.
- Joint safety over agents × time.
- Lifelong RHCR.

It is centralized, with non-reactive uncontrolled agents. Making it
reactive and decentralized is an **obvious next step for this strong
group**. The risk of being scooped is high [own interpretation].

### 1.4 N-agent stability theory for mutual prediction

- **Reflexivity Threshold** (Mahrous & Di Pietro, Oct 2026) [FT]: ρ(Γ)
  threshold with a convergence and impossibility dichotomy.
- **Piliouras & Yu** (EC 2023) [FT]: chaos at scale.
- **Narang et al.** [FT].

Any "mutual prediction stability" theorem on grids must be positioned as
a **discrete/collision-event specialization** of this theory, not as a
new phenomenon.

### 1.5 Decision-dependent, online, safety-aware CP

**Online Conformal Shielding** (Choi et al., Dec 2026) [FT]
- Coupled exogenous and endogenous shift.
- A high-probability average safety-cost guarantee.
- Single-agent, but already "shielding" under performative shift.

### 1.6 Decentralized MAPF and communication robustness

- **HiRiSC** (MST 2026) [ABS via Crossref]: priority inheritance with
  backtracking arbitration, sparse communication, robust to 20% packet
  loss. Empirical.
- **DREAM** (T-RO 2024) [ABS]: interactive obstacles, prediction
  inaccuracy, message delays, drops and reorderings. Continuous.
- **R3R** (2025) [ABS]: asynchronous, range-limited communication,
  infinite-horizon safety. Continuous and deterministic.
- **Causal-PIBT** (AAAI 2021) [FT]: asynchronous moves, reachability.
- **Decentralized Master-Mind** (2026) [ABS]: explicitly identifies
  incompatible joint actions from independent per-agent choices on grids.

### 1.7 Related problem settings that may subsume parts

- **MAPF under delay uncertainty** [ABS]: MAPF-DP (AAAI 2017),
  Robust MAPF (JAIR 2020), Safe MAPF with Time Uncertainty (JAIR 2021).
- **Decentralized CBF frameworks with learned prediction or delays**
  [ABS]: Ballotta (TVT 2025), Zhang VSMANC (AAAI 2025), Navsalkar
  (ICRA 2023), Zhu (RA-L 2021).
- **"A Stackelberg game approach for signal temporal logic motion planning
  with uncontrollable agents"** (NAHS 2026, DOI 10.1016/j.nahs.2026.101757)
  [META only]. Game-theoretic treatment of reactive uncontrollable agents.
  Content not verified.

## 2. Evidence that the remaining gap is less interesting

1. **The guarantee may be either vacuous or trivial** [DED, see
   `system_level_safety_analysis.md`].
   - Union bounds over N·T events make non-asymptotic system guarantees
     conservative.
   - The "everyone waits" fixed point satisfies coverage and safety
     trivially.
   - A useful result must therefore bound progress as well. That is much
     harder, and may need non-CP machinery (potential functions, priority
     arguments).
2. **Deterministic alternatives exist on grids** [FT, PIBT/Causal-PIBT].
   On a grid with reliable local communication, PIBT already gives:
   - **deterministic** collision freedom;
   - reachability (under graph conditions).

   Probabilistic prediction is only needed where communication is absent
   or unreliable, or where agents are not cooperative. In the cooperative
   warehouse setting, reviewers may ask why one would predict rather than
   communicate [own interpretation].
3. **Non-cooperative or mixed settings are better served by continuous
   robotics venues.** The reactive-human/crowd literature (Huang, Binny,
   Huriot) is continuous. Its discrete-grid analogue may be seen as a
   simplification rather than a contribution [own interpretation].
4. **Stage 1/2 baseline results on this repository** (MD-PIBT, Stages
   7–9). These are not new evidence here; they were recorded earlier.
   - They showed that selective replanning produced small effects.
   - They do not support the conformal direction either way.

## 3. Evidence that a narrow part remains (stated with equal caution)

- No verified work gives a **horizon-wide, all-agents** guarantee (type E)
  for **decentralized, mutually reactive** agents on a **grid with
  simultaneous moves**. Search limits in §0 apply.
- No verified work analyses **PIBT-style protocols under message loss or
  delay with formal guarantees**. HiRiSC is empirical, and its full text
  is unread.
- The **frozen fixed point** — calibrated and safe but no progress — is
  not formally analysed in any paper we read. Several papers observe its
  symptoms empirically: Binny's deadlock, Huang's infeasibility, Wang's
  "logical deadlock", CP-Solver's deadlocks.

## 4. Residual risks we could not close

1. Forward citations of MA-ICP, Binny, CP-Solver, Muthali and PIBT (§0).
2. HiRiSC full text.
3. Peer-reviewed venues of CP-Solver, Binny, MA-ICP, Reflexivity
   Threshold and OCS. All are preprints as of our queries.
4. Workshop papers and theses (e.g. Strawn/Lindemann group theses) not
   indexed by our tools.
5. Venue equivalence of arXiv v3 to the IJCAI 2019 PIBT paper [NV].

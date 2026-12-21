# Stage 3 — Task 3: PIBT's decentralization and communication assumptions

PIBT is **not** communication-free. Every statement below is labelled:

| Label | Meaning |
|---|---|
| [FT] | Verified in a full text, with the version given. |
| [DED] | Our own deduction. |
| [NV] | Not verified. |

## 0. Which text was read

**Requested source.** Okumura, Machida, Défago, Tamura, "Priority
Inheritance with Backtracking for Iterative Multi-agent Path Finding",
IJCAI 2019, pp. 535–542 (page range [NV]), DOI 10.24963/ijcai.2019/76
[META: Crossref].

**Access limitation.**
- ijcai.org and doi.org are outside the session's network allowlist. Per
  the Stage 3 rule of no environment changes, we did not request access.
- We therefore read the **arXiv versions** of 1901.11282 [FT]:
  - v1 (31 Jan 2019);
  - v2 (7 Mar 2019);
  - **v3 (23 Jun 2019)**, posted after IJCAI 2019 acceptance and in IJCAI
    format. This is the closest available proxy;
  - **v5 (27 Jun 2022)**, the AIJ journal version, DOI
    10.1016/j.artint.2022.103752.
- That v3 is identical to the IJCAI camera-ready version is **[NV]**.

**Follow-ups read in full** (arXiv):
- winPIBT (1905.10149);
- Time-Independent Planning / Causal-PIBT — AAAI 2021, DOI
  10.1609/aaai.v35i13.17347, arXiv 2005.13187;
- Fujitani et al. (2205.12504);
- Watanabe & Okumura, "Distributed Local Guidance for High-Performance
  MAPF" (2612.12689).

## 1. How PIBT can be decentralized (v3, IJCAI-format text) [FT]

### 1.1 Decentralization claim

v3 lines 65–67 (verbatim): "Since PIBT assumes that agents can only
communicate when located within two hops of each other (e.g., Manhattan
distance 2 in a grid environment), it can be implemented in a fully
decentralized way". Elsewhere: "Our implementation of PIBT can be fully
decentralized without global communication."

### 1.2 The two-hop assumption and interacting groups

v3 lines 373–379 (verbatim): "When two agents located within two hops of
each other move, they might collide in the next step, and they are said to
be directly interacting in that step. For an agent a_i, a group of
interacting agents A_i(t) ⊆ A is then defined by transitivity over direct
interactions in a timestep t."

### 1.3 Group identification is assumed, not designed

v3 line 465: "We assume that the groups of interacting agents A(t) are
**fully identified prior to starting the algorithm**."

v5 (AIJ), lines 1170–1172, adds two points:
- the groups "are fully identified prior to starting a PIBT process for
  one timestep";
- the group *may require multi-hop communication*, because it is a
  transitive closure.

**[DED]** A transitive closure of two-hop contacts can span the whole
connected cluster of agents. In dense warehouse traffic that may be most
of the fleet. "Local" communication can then still mean *multi-hop
propagation across the cluster* within one timestep.

### 1.4 What information is exchanged

From v3 lines 560–567 and v5 lines 1173–1187 [FT]:

1. **Priorities.**
   - Agents must know the priorities of the others before deciding (v5:
     "PIBT requires agents to know others' priorities before deciding on
     the next nodes").
   - Naively this costs |A|² messages. The update rule (η_i incremented,
     reset on reaching the goal) lets agents store priorities and
     communicate only when one is reset.
2. **Priority-inheritance requests.**
   - "communication between agents corresponds to calling PIBT (priority
     inheritance)".
   - The caller asks a lower-priority agent occupying the desired node to
     move away; that agent inherits the priority. The request carries the
     caller's identity and intended node [DED from Algorithm 1].
3. **Backtracking results.**
   - "and when the procedure returns a value (corresponding to
     backtracking)".
   - The reply is valid (moved) or invalid (stuck).
   - "each agent sends a backtracking message at most once in each
     timestep".
4. **Cost.** O(|A|) messages per timestep, or fewer, in proportion to the
   size of the interacting group.

### 1.5 Synchronization

- v5 line 141: "for each timestep, each agent performs atomic action in a
  synchronized manner".
- All PIBT versions assume a discrete, synchronous timestep. Every agent
  finishes the inheritance/backtracking protocol *before* anyone moves
  [FT, v3/v5 model].
- v5 lines 1190–1193: rotations "might be difficult to realize due to
  synchronization problems". The paper gives a rotation-free variant.
- v5's physical robot demo (line 2415): "The robots were controlled in a
  **centralized, synchronized, and online** mode". The hardware
  demonstration was therefore **not** decentralized.

### 1.6 Message delay and loss

- **Not discussed in any PIBT version we read** [FT, negative finding:
  search for "message", "delay", "loss", "fail", "asynchron" in v1, v2, v3
  and v5].
- v3 future work (line 1219): "3) adapting the model to asynchronous
  communication and movements".
- v5 future work (lines 2442–2444): "considering asynchrony … there exists
  a significant gap in practical situations mainly because of the
  asynchrony".

### 1.7 Does reachability survive communication failure?

**The theorem (v3 Theorem 2) [FT].** If every pair of adjacent nodes lies
on a simple cycle of length ≥ 3, all agents reach their destination
within diam(G)·|A| timesteps.

**How the proof works [FT].**
- The highest-priority agent reaches its goal within diam(G) steps (Lemma
  1).
- Priorities then rotate through the η rule.

**Why failures break it [DED].**
- The proof presupposes:
  - (a) unique, globally consistent priorities;
  - (b) complete inheritance/backtracking within the group, every step;
  - (c) synchronous execution of the resulting moves.
- A lost or delayed request, or a lost backtrack reply, breaks (b).
  Inconsistent priority views break (a).
- The theorem says nothing about such executions. Reachability under
  communication failures is therefore **not established**.
- Under message loss, even **collision-freedom** is not established:
  - Suppose an agent moves on a stale "valid" reply.
  - Or suppose two agents both believe they hold the highest priority.
  - Either could produce vertex or swap conflicts.
  - Whether a conservative default prevents this ("wait on timeout")
    depends on an implementation detail the paper does not specify.
  - Waiting by default would preserve vertex safety only if the agent that
    caused the wait also behaves conservatively; it would forfeit Lemma 1's
    progress argument [DED].

## 2. Follow-up work on asynchrony and communication

### 2.1 Causal-PIBT (Okumura, Tamura, Défago, AAAI 2021) [FT]

**Model**
- Event-based, asynchronous *activations*: "there is no synchronization
  between agents" (line 434).
- "at most one agent is activated at any time" (line 434), a
  serialization assumption.
- Activations are fair: every agent is activated at least once in any
  sufficiently long period (line 439).

**Interactions are atomic and reliable**
- Interactions change several agents' variables *atomically* (line 444).
- "We assume that interactions are performed by communication between
  agents, but the detailed implementation is not relevant to this paper"
  (lines 450–451).

**Guarantees**
- Theorem 1: deadlock-recovery.
- Theorem 2: reachability in biconnected graphs if |A| < |V|.
- The model excludes vertex and following conflicts (line 425).

**Evaluation.** Simulated stochastic delays of *moves* (MAPF-DP).

**Conclusion [DED].**
- Causal-PIBT removes the synchronous-*movement* assumption.
- It replaces synchronous messaging with **atomic, reliable, serialized
  interactions**.
- It does **not** address message loss, message delay inside an
  interaction, or crash failures. The paper mentions crashes only as a
  motivating extreme case for delays (line 49).

### 2.2 winPIBT [FT]

Presented "in centralized fashion". The paper states that "winPIBT with
decentralized fashion faces some difficulties" (lines 519–520).

### 2.3 Fujitani et al., PIBT with temporary priority for MAPD [FT]

- Describes PIBT as deciding moves "through communications only" with
  neighbouring agents (line 17).
- Assumes synchronized actions (line 135).

### 2.4 Watanabe & Okumura, Distributed Local Guidance [FT]

- "Distributed" means **multi-threaded parallel computation** of guidance
  over agent groups (lines 60–69, 184).
- "All agents act synchronously" (line 98).
- This is not robot-level decentralization or communication robustness.

### 2.5 Other decentralized-MAPF work with communication [ABS only]

- **DREAM** (T-RO 2024) handles "message delays, drops, and reorderings".
  It is continuous, not PIBT.
- **R3R** (arXiv 2025) is asynchronous with range-limited communication.
  It is continuous and deterministic.
- **Decentralized Master-Mind** (arXiv 2026) uses communication rounds to
  refine joint actions on grids.

**Gap check.** No verified paper analyses PIBT (or a PIBT-like
priority-inheritance protocol) under *message loss or delay* with
retained safety or reachability guarantees. This is a negative search
result:
- it is limited to the sources above;
- forward-citation search was unavailable (see `counter_evidence.md`).

## 3. Relevance to the candidate direction [own interpretation]

1. Calling PIBT "decentralized" in our work requires stating its
   assumptions:
   - synchronous rounds;
   - reliable two-hop (possibly multi-hop) messaging;
   - consistent priorities;
   - completion of the protocol before movement.
2. A prediction-based variant replaces some messages with *predictions of
   neighbours' moves*. The safety argument then shifts from protocol
   correctness to prediction coverage. That reintroduces every issue in
   `system_level_safety_analysis.md`.
3. **Robustness of PIBT to communication failures** is a narrower, more
   classical question, and is unaddressed in the literature we verified.
   It may be a cleaner contribution than the conformal-prediction
   direction. It is also closer to distributed-systems theory, where
   impossibility results may apply:
   - FLP-type results for asynchronous consensus;
   - lossy-link results.

   We did **not** verify whether such results are directly applicable
   [NV].

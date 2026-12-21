# Stage 2: Focused verification of the candidate research gaps

Date: 2026-12-21.

**Scope.** Literature and repository verification only. No algorithm design, no code changes, no experiments; no repository code was executed. All Stage 1 files in `research_recon/` are unchanged.

## Files

| File | Content |
|---|---|
| `paper_verification.md` | The 8 priority items (9 papers), each with the requested fields: problem, observation and communication, prediction or uncertainty model, conflict resolution, guarantees and conditions, reactivity, what is not addressed, repository. Also a table of the Gap 1 papers found in this stage. |
| `gap_reassessment.md` | The 5 gaps × fields A–F, plus the final recommendation. |
| `data/access_log.md` | What was and was not accessible, versions, PDF hashes, repository commits, HTTP notes. |
| `data/search_log.md` | Consensus searches run in Stage 2 and their limitations. |

## Access limitations (no gaps filled by assumption)

**Abstract only (full text not accessible):**
- **HiRiSC.** IOP subscription; no preprint found.
- **Forecast-MAPF.** IEEE; no preprint. The arXiv ids tried in Stage 1 were different papers.
- **When to Switch.** IEEE TNNLS; no preprint.

For these three, every paper-level statement is [AB]. Forecast-MAPF and When to Switch were supplemented by their official repositories [RV].

**Substitute text:**
- **DHC-R** was read from the author's thesis in the official repository, not the LNCS paper.

**Repositories:**
- MAPF-World's repository URL (from the paper) is not publicly accessible (HTTP 403).
- No repositories were found for CS-PIBT, Work Smarter, Huriot or HiRiSC.

**Versions:**
- Papers read from arXiv were not compared with their proceedings versions.
- Dixit et al. was read as v1 (PMLR template, "vol XX").

## Main findings

1. **Gap 1 (calibrated uncertainty with reacting agents) is largely addressed as stated in Stage 1.**
   - At least five 2024–2026 papers explicitly treat conformal prediction under agent interaction or "endogenous distribution shift":
     - Binny et al.;
     - Mirzaeedodangeh et al.;
     - Cherenson & Panagou (MA-ICP);
     - Huang et al.;
     - Wang et al.
   - Online conformal methods (ACP; CDT and Huriot) need no exchangeability at all.
   - Stage 1's statement was true only of the two CP papers read at that time.
   - A narrower residual issue was not addressed by the papers read: **discrete, many-agent, symmetric, online, per-step-safe calibration in decentralized grid MAPF**.
2. **Gap 2 (neighbour-goal dependence) is weak.**
   - MAPF-GPT's noGoal ablation [FT]: success-rate changes of −3.0 to +6.4 points per map set.
   - MAPF-World's goal-token ablation and Work Smarter's goal-image test point the same way.
3. **Gap 3 overlaps Gap 1 at the mechanism level.**
   - It is partially addressed by Huriot (continuous, decentralized) and CP-Solver (grid, centralized).
   - HiRiSC, abstract only, is the unread risk.
4. **Gap 4 is mainly an evaluation or benchmark gap.**
5. **Gap 5 is partially addressed** (empirical for learned MAPF; guaranteed only in classical or continuous settings).
   - A narrow question on the communication assumptions of PIBT-style shields remains.
   - It is pending a check of Okumura et al.'s decentralized PIBT analysis.

**Repository observations relevant to all gaps:**
- Forecast-MAPF evaluates with POGEMA `collision_system: soft`. In that mode the **environment** reverts conflicting moves.
- When to Switch uses `block_both`.
- DHC-R's environment reverts colliding agents.
- So collision avoidance in these learned methods partly depends on simulator rules [RV].

## Recommendation (no algorithm design)

1. **Primary:** Gap 1 + Gap 3, merged and narrowed to the discrete, decentralized, many-agent grid setting.
2. **Secondary, conditional:** Gap 5, narrowed to the message assumptions of PIBT-style shields. Pursue only if Okumura et al.'s analysis does not already settle it.

The verification steps that must come before any design are listed under "F" in `gap_reassessment.md`. The most important:
- HiRiSC full text;
- performative-prediction and decision-dependent CP results;
- forward citations of Binny 2025 and Mirzaeedodangeh 2026;
- the decentralized PIBT section of Okumura et al.

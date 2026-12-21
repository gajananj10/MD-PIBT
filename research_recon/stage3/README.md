# Stage 3 — Deep verification of the candidate research gap

**Candidate direction (a hypothesis, not a novelty claim):**
uncertainty-aware decentralized coordination in multi-agent grid
environments with mutually reactive agents. Can individually calibrated
predictions yield system-level safety assurances?

Stage 3 is literature and analysis only:
- no algorithm design;
- no implementation;
- no experiments;
- no changes to repositories, environments, or Stage 1/2 files.

## Verdict

**"Narrow gap remains, but novelty is uncertain."** Reasons are in
`final_gap_assessment.md`.

## Files

| File | Task | Content |
|---|---|---|
| `literature_verification.md` | 1 | 36 papers/groups across the 8 areas. Per paper: reactive?, prediction→behaviour?, C/D, guarantee type, collision, progress, grid limits, evidence label. |
| `system_level_safety_analysis.md` | 2 | Formal A–F guarantee types and why they are not interchangeable. Why individual coverage does not imply system safety: multiplicity, correlation, simultaneity, feedback, frozen fixed point, shift, accumulation. Theorems are separated from our deductions. |
| `pibt_communication_analysis.md` | 3 | PIBT v1/v2/v3/v5 and follow-ups: the two-hop assumption, interacting groups, messages, synchrony, message loss (not treated anywhere), and reachability under failures (not established). |
| `hirisc_verification.md` | 4 | Full text **not obtained**. Records the metadata, the deposited abstract (verbatim) and the deposited references. The method is not reconstructed. |
| `counter_evidence.md` | 5 | Work that addresses or weakens the direction, plus residual risks, including the **unavailable forward-citation search**. |
| `final_gap_assessment.md` | 6 | Answers to the 8 questions, the verdict, and abandonment criteria. |
| `data/access_log.md` | — | Downloaded full texts with hashes, metadata sources, and refused hosts. |
| `data/search_log.md` | — | Consensus, arXiv and Crossref queries. |

## Verification status (summary)

**Full text read (arXiv), 22 new papers**
- performative prediction: Perdomo, Narang, Piliouras–Yu, Reflexivity
  Threshold;
- adaptive and feedback CP: ACI, Fannjiang;
- multi-agent and joint CP: Muthali, Cleaveland, CopulaCPTS, Yu STL,
  MA-COPP, Vlahakis;
- shielding: Online Conformal Shielding;
- PIBT: v1, v2, v3 and v5;
- PIBT follow-ups: winPIBT, Causal-PIBT, DLG, Fujitani;
- grid MAPF with CP: CP-Solver.

**Reused from Stage 2 (full text)**
- interactive CP: Binny, Mirzaeedodangeh, MA-ICP, Huang, Wang;
- CP-based safety: Huriot, CDT, Dixit.

**Abstract only:** about 15 counter-evidence papers from Consensus, among
them:
- DREAM, R3R, Decentralized Master-Mind, VSMANC;
- Navsalkar, El Yamani, Ballotta, Zhu;
- MAPF-DP, Robust MAPF, Safe MAPF with Time Uncertainty.

**Metadata only:** HiRiSC (plus its abstract deposited in Crossref),
ISRIMT 2026, NAHS 2026 Stackelberg, NeurIPS 2023 online performative
gradient descent.

**Not verified**
- that IJCAI 2019 PIBT equals arXiv v3;
- that the arXiv texts equal the published versions;
- NeurIPS venues for ACI and Narang;
- citation of the conditional-coverage impossibility result (from
  memory).

## Access limitations

1. **Forward citations could not be searched.** Semantic Scholar,
   OpenAlex, Google Scholar and doi.org are outside the allowlist, and the
   rules forbid environment changes. This is the largest residual risk.
2. **HiRiSC full text:** subscription, no preprint, publisher host not
   allowed.
3. **IJCAI 2019 PIBT:** ijcai.org is not allowed, so arXiv v3 was the
   proxy.
4. **export.arxiv.org** is refused, so the arXiv HTML search was used.
5. Several key competitors are **preprints** (MA-ICP, CP-Solver, Binny,
   Reflexivity Threshold, OCS). Their claims are not peer-reviewed.

## Notes on Stage 2 consistency

- Stage 2 files are unchanged.
- Stage 3 **refines** Stage 2's recommendation, and adds new competitors
  not known in Stage 2:
  - the Reflexivity Threshold;
  - Online Conformal Shielding;
  - Decentralized Master-Mind.
- These further narrow the primary direction.
- HiRiSC's deposited abstract (already quoted in Stage 2) states
  "priority inheritance with backtracking-based local arbitration" and
  robustness to 20% packet loss. Stage 3 therefore judges the secondary
  "PIBT under message loss" direction to be **empirically pre-empted**.
  Formal guarantees remain unverified.

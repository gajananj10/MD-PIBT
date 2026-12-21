# Stage 3 — access log

All downloads came from arxiv.org/pdf/<id>, with User-Agent
"research-recon-script/0.1". PDFs and text extractions are kept in the
session scratchpad only. They are **not committed**, for copyright
reasons. Hash = first 16 hex characters of SHA-256.

## Full texts obtained (arXiv)

| Local file | arXiv id (version) | Paper | SHA-256 (16) | Bytes |
|---|---|---|---|---|
| perdomo.pdf | 2002.06673 (v4) | Performative Prediction | af963c3c2aeafd7d | 539830 |
| narang.pdf | 2201.03398 (v2) | Multiplayer Performative Prediction | 940e3ef8cf52f65a | 7677126 |
| piliouras.pdf | 2201.10483 (v1) | Multi-agent Performative Prediction: … Chaos | 0ea8550a6594182e | 1084494 |
| reflex.pdf | 2610.29577 (v1) | The Reflexivity Threshold | 8dd9cd5e5b802e5f | 409703 |
| aci.pdf | 2106.00170 (v3) | Adaptive Conformal Inference Under Distribution Shift | 15f35bf6d3ff2abf | 1210440 |
| fannjiang.pdf | 2202.03613 (v5) | CP Under Feedback Covariate Shift | 1aa9096f151423e1 | 3814248 |
| muthali.pdf | 2304.00432 (v2) | Multi-Agent Reachability Calibration with CP | 1f81a43ae27fbe35 | 4236331 |
| cleaveland.pdf | 2304.01075 (v5) | CP Regions for Time Series using LCP | 9b465b284b8f4dcd | 642936 |
| copula.pdf | 2212.03281 (v4) | Copula Conformal Prediction | 34190375d282e549 | 2411742 |
| yu_stl.pdf | 2312.04242 (v4) | STL Control Synthesis among Uncontrollable Agents with CP | a5d32f247f589934 | 772869 |
| macopp.pdf | 2403.16871 (v2) | Conformal Off-Policy Prediction for Multi-Agent Systems | 82790a312654c96d | 921747 |
| vlahakis.pdf | 2504.04615 (v2) | Conformal Data-driven Control … Collaborative STL | c4ab96158c6f2d1b | 597423 |
| ocs.pdf | 2612.10763 (v1) | Online Conformal Shielding | 56b3294632e78d03 | 3769810 |
| pibt_v1.pdf | 1901.11282v1 | PIBT (31 Jan 2019) | ad6baf71ac99b29f | 850034 |
| pibt_v2.pdf | 1901.11282v2 | PIBT (7 Mar 2019) | e799a6c10886d617 | 406036 |
| pibt_v3.pdf | 1901.11282v3 | PIBT (23 Jun 2019; IJCAI-format proxy) | a0ae0084e1acf836 | 398258 |
| pibt_v5.pdf | 1901.11282v5 | PIBT (27 Jun 2022; AIJ) | 47f27f86ea96e2be | 2816290 |
| winpibt.pdf | 1905.10149 (v5) | winPIBT | 1e225ee37d667ead | 996229 |
| tip.pdf | 2005.13187 (v3) | Time-Independent Planning (Causal-PIBT) | 9d0663bcdb99a313 | 536064 |
| dlg.pdf | 2612.12689 (v1) | Distributed Local Guidance for MAPF | b7f412222a70afe9 | 703592 |
| fujitani.pdf | 2205.12504 (v1) | Deadlock-Free MAPD with Temporary Priority | 2461e399829cb588 | 1247324 |
| strawn.pdf | 2507.22282 (v1) | MAPF Among Dynamic Uncontrollable Agents (CP-Solver) | 9e6e90515753d600 | 2227456 |

Stage 2 full texts were reused, not re-downloaded:
- Binny & Dixit;
- Mirzaeedodangeh et al.;
- MA-ICP;
- Huang ICP;
- Wang et al.;
- Huriot & Sibai;
- CDT;
- Dixit et al.;
- CS-PIBT;
- Work Smarter.

Their hashes are in `../../stage2/data/access_log.md`.

**Version note.** "(vN)" is the version served at download time (the
latest), as reported by the arXiv abstract page. The PIBT versions were
fetched explicitly by version suffix.

## Metadata obtained

- Crossref works records for all DOIs cited in
  `../literature_verification.md`.
- The HiRiSC record (DOI 10.1088/1361-6501/ae891d) includes:
  - a deposited abstract;
  - 39 deposited references;
  - licence (iop-standard);
  - funders.

## Refused or not attempted

| Host | Status | Reason |
|---|---|---|
| export.arxiv.org | Refused by proxy | Not in allowlist. We used arxiv.org/search HTML instead. |
| doi.org | Refused by proxy | Not requested: the Stage 3 rules forbid environment changes. |
| iopscience.iop.org | Not attempted | Not in allowlist; the content is subscription-licensed in any case. |
| ijcai.org | Not attempted | Not in allowlist. arXiv v3 was used as the proxy for the IJCAI 2019 PIBT paper. |
| Semantic Scholar / OpenAlex / Google Scholar | Not attempted | Not in allowlist. Forward-citation search was therefore impossible. |

No environment, network or allowlist change was requested in Stage 3.

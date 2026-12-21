# Research reconnaissance: decentralized MAPF in dynamic and uncertain environments

**What this is.** A literature and repository reconnaissance for a PhD direction in decentralized multi-agent path finding (MAPF) under
dynamics, prediction, uncertainty, partial observability and imperfect communication.

**What this is not.**
- It contains **no** algorithm design, code changes or experiments.
- Nothing in the MD-PIBT implementation, `research/`, `results/` or any earlier stage was modified.
- All work lives in this directory.

| File | Content |
|---|---|
| [`literature_map.md`](literature_map.md) | Categories A–I, per-category synthesis, and a cross-category matrix with a claim class on every cell |
| [`paper_catalogue.csv`](paper_catalogue.csv) | 87 papers: verified bibliography, DOI status, arXiv id, categories, repository, full-text status, claim class |
| [`top_15_technical_analysis.md`](top_15_technical_analysis.md) | All Task 3 fields for 15 papers, each classified; based on full texts |
| [`repository_analysis.md`](repository_analysis.md) | 17 official repositories read at recorded commits (not executed); paper–code comparison |
| [`preliminary_research_gaps.md`](preliminary_research_gaps.md) | 7 candidate gaps × 5 questions, with counter-evidence and an assessment |
| [`references.md`](references.md) | Exact references with DOI / arXiv and per-entry verification flags (generated) |
| `data/doi_verification_status.csv` | DOI verification status, recorded separately (requirement 2) |
| `data/bib_verification.csv`, `data/bib_followup.json` | Raw Crossref and arXiv verification output. The HTTP cache (`data/http_cache/`) is git-ignored; the request log `data/http_log.txt` is kept |
| `data/counter_evidence_searches.md` | The 4 counter-evidence searches and the relevant hits |
| `data/consensus_search_records.jsonl` | Raw records from 11 first-pass Consensus searches |
| `data/repositories_inspected.csv` | Repository, remote, commit, commit date |
| `data/paper_catalogue_v1_premerge.csv` | Catalogue before the bibliographic merge (kept, not overwritten) |
| `tools/` | Scripts: `build_catalogue.py`, `verify_bib.py`, `verify_followup.py`, `merge_bib.py`, `make_references.py` |

---

## Claim classification

Every paper-level claim in these files carries one of the following classes (requirement 3).

| Class | Tag(s) used | Meaning |
|---|---|---|
| **Full-text verified** | FT, [FT], [P-FT] | Stated in the full paper. The copy inspected (official or arXiv version) is named in `top_15_technical_analysis.md` and in the catalogue column `full_text_inspected`. |
| **Abstract verified** | AB, [A], [P-AB] | Stated in the abstract only (Consensus record or arXiv abstract page). Algorithmic details, guarantees, results and limitations are **not** inferred from abstracts or titles (requirement 4). |
| **Metadata only** | MD, [MD] | Bibliographic record only (Crossref, OJS meta tags, or a title). |
| **Repository verified** | RV, [R] | Read in the source code at the commit in `data/repositories_inspected.csv`. **No code was built or executed**, so nothing is "tested". |
| **Not verified** | NV | Searched for but not found in what I could access. This is not evidence of absence. |
| Interpretation | [I] | My own reading or synthesis. It is not attributed to any paper. |

**Limits of "Full-text verified".**
- Full texts were read through extracted text: abstract, introduction, conclusion, limitation sections, appendices where referenced, and
  keyword-targeted extraction of assumptions, guarantees, communication, observation, baselines, metrics and limitations.
- It is **not** an exhaustive line-by-line reading. Numeric values in tables and figures were generally not extracted.
- For 10 of the 15 papers, the arXiv version was read rather than the official version. Strawn et al. has only an arXiv version. These are marked; versions can differ.

## Bibliographic verification

**Crossref (requirement 2).**
- `tools/verify_bib.py` queries Crossref with an on-disk cache (`data/http_cache/`) and a request log (`data/http_log.txt`).
- Requests are spaced 2 s apart. On HTTP 429/503 it backs off exponentially (2 → 4 → 8 → 16 s, capped at 60 s, honouring `Retry-After`, at
  most 4 tries) and has a per-host circuit breaker. A failed request is never retried in a tight loop.
- The run hit 29 HTTP 429 responses; all were absorbed by backoff. Repeated runs read from the cache.
- The User-Agent is generic. No personal data was sent.

**DOI acceptance rule.**
- A DOI is accepted automatically only if Crossref title similarity is ≥ 0.92 **and** the first-author family names match.
- Three DOIs were accepted after manual review. Each reason is written in the entry (`references.md`, `bib_notes`):
  - Hönig 2019: a diacritic mismatch in the author check.
  - ACHORD: a compound surname.
  - RHCR: the first query matched a wrong record; a targeted title query found the right one.

**Result (87 papers).**
- 75 automatic DOI matches and 3 manual DOI matches.
- 9 without a DOI. All 9 have a verified arXiv id; 7 are preprints, and 2 have a venue that is not verified (POGEMA as ICLR 2025, Dixit et
  al. as L4DC).
- Authors are now taken from Crossref or arXiv for **all 87** entries.

**Year differences.**
- The Crossref "issued" year sometimes differs from the conference or event year, for example:
  - Stern et al.: event year SoCS 2019; Crossref says 2021 because of the OJS back-catalogue.
  - Grover et al.: online 2022; issue 2023 per a snippet only, **not verified**.
- These are flagged in `year_or_venue_discrepancy`. Uncertain bibliographic fields are marked explicitly in each entry.

**Stale columns.** In `paper_catalogue.csv`, the columns `identifier` and `verification` are first-pass values kept for traceability. They
are superseded by `doi`, `doi_status`, `arxiv_id` and `authors_source`.

## Network environment and access limitations

**Environments.**
- The shared **Default** environment was **not modified** (requirement 1).
- A separate personal environment, **"MD-PIBT"**, was created for this session. Hosts were added to it with the user's approval on each
  card: arxiv.org, api.crossref.org, jair.org, ojs.aaai.org, aamas.csc.liv.ac.uk, par.nsf.gov and whoenig.github.io.

**Access limitations observed.**
- **AAMAS proceedings host:** the download of the official Chiva Gil et al. PDF did not complete (the connection returned no HTTP status).
  The arXiv version was used instead.
- **Official versions not read** for MATS-LP, MAPF-GPT, PRIMAL2, DCC, RMADER, DREAM, Zhu, Lindemann and Grover. The arXiv versions were read;
  the official versions may differ.
- **Consensus free plan:** results give no DOIs. All DOIs come from Crossref.
- **The corpus is a reconnaissance sample, not a systematic review.** It comes from 11 first-pass Consensus searches (409 unique records),
  targeted web searches, and 4 counter-evidence searches. There was no full snowballing through reference lists.
- **Counter-evidence hits** in `data/counter_evidence_searches.md` are abstract-level and **not** merged into the catalogue or verified in
  Crossref.
- **No repository was executed.** Two behavioural questions remain open because of this; see the manual-verification list below.

---

## 1. Summary of the research landscape

The summary below is interpretation [I]; the supporting evidence for each point is cited inline.

**Three communities.** The area splits into three communities with different notions of safety.
- **Discrete robust execution.** k-robust plans, MAPF with time uncertainty, ADG/TPG execution. These give **deterministic guarantees**
  under bounded own-agent disturbances, using centralized planners [FT: Atzmon 2020, Shahar 2021, Hönig 2019].
- **Continuous decentralized trajectory planning.** These give guarantees **conditional on communication assumptions** (RMADER: a known
  delay bound, no drops [FT]) or minimise collision probability (DREAM, with delays and drops [FT]). Formal deadlock analysis exists for
  reactive controllers [FT: Grover; AB: Chen 2024 and others].
- **Learned decentralized grid MAPF.** PRIMAL2, DCC, Follower, MATS-LP, MAPF-GPT. These scale to thousands of agents and claim **no
  guarantees** [FT: MAPF-GPT, "lacks theoretical guarantees"].
  - In the evaluations, the **environment resolves conflicts** [FT: Follower, "only one of them succeeds while the rest stay put"; RV:
    POGEMA, DHC/DCC, PRIMAL2].
  - Neighbour intent is mostly derived from **known goals** [FT: MATS-LP stated assumption; MAPF-GPT goal tokens; PRIMAL2 A* maps].

**Prediction with calibrated uncertainty** (conformal prediction) has reached MAPF only through a centralized ECBS variant. Both CP papers
read assume the predicted agents are **not influenced** by the planner [FT: Strawn 2025 preprint; Lindemann 2023].

**Grid MAPF with uncontrolled moving agents** and **learned MAPF under packet loss** were thinner in the first-pass corpus. The
counter-evidence search showed both are being populated by 2023–2026 work [AB: DHC-R, HiRiSC, Qiu et al., MA-DyRoLT].

**Deadlock** is well studied in both continuous and grid settings [AB: S4 hits].

## 2. The ten most relevant papers

These are the most relevant to the stated interests, not the most cited [I]. Full analyses are in `top_15_technical_analysis.md`.

| # | Paper | Why |
|---|---|---|
| 1 | Strawn et al. 2025, *MAPF Among Dynamic Uncontrollable Agents with Statistical Safety Guarantees* (arXiv 2507.22282, **preprint**) | Prediction plus conformal regions inside a MAPF solver; the closest existing "predictive MAPF with guarantees" |
| 2 | Skrynnik et al., *Decentralized MCTS for Partially Observable MAPF* (AAAI 2024, DOI 10.1609/aaai.v38i16.29703) | Decentralized look-ahead with explicit neighbour simulation; states its goal-knowledge assumption |
| 3 | Andreychuk et al., *MAPF-GPT* (AAAI 2025, DOI 10.1609/aaai.v39i22.34477) | Strongest learned decentralized baseline family; observation design and limitations documented |
| 4 | Skrynnik et al., *Learn to Follow* (AAAI 2024, DOI 10.1609/aaai.v38i16.29704) | Communication-free decentralized lifelong MAPF; explicit environment conflict-handling |
| 5 | Atzmon et al., *Robust MAPF and Executing* (JAIR 67, 2020, DOI 10.1613/jair.1.11734) | k-robustness, robust execution policies, delayed communication |
| 6 | Kondo et al., *Robust MADER* (RA-L 2024, DOI 10.1109/LRA.2023.3342561) | Decentralized planning with a provable guarantee under bounded communication delay |
| 7 | Şenbaşlar & Sukhatme, *DREAM* (T-RO, DOI 10.1109/TRO.2024.3509015) | Decentralized; interactive dynamic obstacles; message delays and drops |
| 8 | Hönig et al., *Persistent and Robust Execution of MAPF Schedules in Warehouses* (RA-L 2019, DOI 10.1109/LRA.2019.2894217, manually reviewed) | ADG: the execution-robustness foundation for lifelong MAPF |
| 9 | Damani et al., *PRIMAL2* (RA-L 2021, DOI 10.1109/LRA.2021.3062803) | Decentralized lifelong learned MAPF with a hand-crafted intention forecast |
| 10 | Zhu et al., *Learning Interaction-Aware Trajectory Predictions for Decentralized Multi-Robot Motion Planning* (RA-L 2021, DOI 10.1109/LRA.2021.3061073) | Communication-free coordination via learned prediction; states its observation assumptions |

The runners-up, also analysed in full: Shahar et al. 2021 (JAIR), Lindemann et al. 2023 (RA-L), Ma et al. DCC (RA-L), Grover et al.
(IJRR), Chiva Gil et al. (AAMAS 2025).

## 3. Five potentially interesting research gaps

These are preliminary, carry **no novelty claim**, and come with their counter-evidence in `preliminary_research_gaps.md`.

1. **Calibrated uncertainty for predictions of mutually reactive agents in decentralized graph coordination.**
   - Conformal guarantees in the papers read assume non-reactive others [FT].
   - Risk: the conformal-control literature has not been fully read (e.g. huriot2025conformaldec).
2. **Dependence of decentralized learned MAPF on privileged neighbour-goal information.**
   - This concerns prediction under genuinely unknown goals, and is mainly an evaluation question.
   - Risk: MAPF-GPT's noGoal ablation [FT exists; numbers NV], When to Switch, MAPF-World.
3. **Decentralized discrete conflict resolution with safety margins derived from measured prediction error.**
   - A k-robust-like idea, but for others' behaviour.
   - Risk: CS-PIBT shielding, HiRiSC, k-robust / MAPF-TU.
4. **Lifelong decentralized grid MAPF with uncontrolled, partially observed moving agents.**
   - Mainly a benchmark and evaluation gap: the POGEMA-based evaluations inspected have none [RV, FT].
   - Risk: rapidly growing 2025–2026 work.
5. **Graceful, guarantee-carrying degradation of decentralized grid coordination under communication loss.**
   - Risk: DHC-R and HiRiSC (empirical), RMADER and DREAM (continuous), Atzmon (classical).

**Assessed as well studied** (not recommended as stand-alone gaps): deadlock recovery and congestion; scalability for throughput.

## 4. Items needing manual verification

**Bibliographic**
- DOIs with the prefix **10.65109** (AAMAS records in Crossref): Chiva Gil et al. (10.65109/hhpp1298) and Okumura LaCAM3
  (10.65109/yqid4918). Also the same-title RHCR AAMAS 2020 record (10.65109/pckl2695).
- Manually accepted DOIs: Hönig 2019, ACHORD, RHCR.
- Grover et al., IJRR volume and issue 42(6) 2023: not verified.
- Venues of POGEMA (ICLR 2025?) and Dixit et al. (L4DC 2023?): from Consensus only.
- Strawn et al. 2025: no peer-reviewed venue found (preprint).

**Version differences**
- Compare the official and arXiv versions for the 10 papers read from arXiv (the 9 listed under access limitations, plus Chiva Gil et al.).
- MAPF-GPT footnote: earlier versions, including AAAI'25, report different SCRIMP results "due to a technical error".

**Paper–code**
- Follower: does POGEMA `collision_system: soft` match the paper's "only one succeeds" rule? Needs execution or a deeper code reading.
- PRIMAL2: the code sums forecasts of *all* agents before cropping, whereas the paper says "nearby agents".
- ALPHA: the public repository (single commit, 2026-09-30, "PRIMAL3 backbone") cannot be matched to the ICRA 2024 paper.
- RMADER: how agents obtain obstacle trajectories in the paper's experiments (NV); the earlier conference version's venue.

**Content not extracted**
- DREAM's three baselines.
- MAPF-GPT noGoal ablation numbers.
- MATS-LP's third map type.
- PRIMAL2's lifelong baselines.

**Full texts not read that bear directly on the gaps**
- huriot2025conformaldec, dixit2023adaptive, muthali2023reach
- veerapaneni2024improving, veerapaneni2025worksmarter
- HiRiSC, DHC-R, When to Switch, MAPF-World, Forecast-MAPF (now Crossref-verified: IROS 2026, DOI 10.1109/iros61738.2026.11777561)
- Qiu et al. 2026, PRISM

**Counter-evidence hits**
- All abstract-level and not Crossref-checked.

## 5. Recommended next investigation steps

These are still reconnaissance steps; no design or experiments are proposed.

1. **Close the highest-risk prior-work checks first.** Read in full:
   - huriot2025conformaldec and dixit2023adaptive, plus a targeted search on interactive or multi-agent conformal prediction (gap 1 above);
   - the MAPF-GPT noGoal ablation, When to Switch and MAPF-World (gap 2);
   - CS-PIBT shielding and HiRiSC (gap 3).
2. **Systematic search.** Snowball backward and forward from CP-Solver, MATS-LP, MAPF-GPT and Atzmon 2020, using reference lists and
   citing papers, to turn the reconnaissance into a scoped review. Record the inclusion criteria.
3. **Resolve the bibliographic items** in §4, especially the 10.65109 DOIs and the official versions of arXiv-read papers.
4. **Decide one evaluation question to make precise** (for example gap 2 or gap 4) before any method design. The question should state the
   observation, communication and safety assumptions explicitly, using the claim-class tables here as the reference for what prior work
   assumes.
5. **Only with explicit approval:** run the official repositories, starting with POGEMA-based Follower, MATS-LP and MAPF-GPT, to answer
   the paper–code questions in §4. That is the first step that would involve execution. It is not done here.

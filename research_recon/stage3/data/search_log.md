# Stage 3 — search log

All searches were run on 2026-12-21. HTTP User-Agent:
"research-recon-script/0.1". No personal data was sent.

## Consensus (semantic search; one query at a time)

### C1

- **Query:** "decentralized multi-robot collision avoidance where every
  robot uses conformal prediction of the others, mutual prediction,
  system-level safety guarantee"
- **Page size:** 30.
- **Results link:**
  https://consensus.app/quick/?q=decentralized+multi-robot+collision+avoidance+where+every+robot+uses+conformal+prediction+of+the+others%2C+mutual+prediction%2C+system-level+safety+guarantee&utm_source=claude_desktop
  (link as returned by the tool).
- **Relevant hits:**
  - Huriot & Sibai 2025;
  - Zhu et al. 2022 (B-UAVC);
  - Dixit et al. 2023;
  - Strawn et al. RA-L 2023;
  - Lindemann et al. RA-L 2023;
  - Navsalkar et al. ICRA 2023;
  - El Yamani et al. 2026;
  - R3R 2025;
  - Ballotta et al. TVT 2025;
  - Zhu et al. RA-L 2021;
  - Janković et al. 2023 (CBF liveness);
  - Lekeufack (CDT) 2024.

### C2

- **Query:** "multi-agent path finding on grids with learned or
  probabilistic predictions of other agents, probabilistic collision
  guarantees, decentralized"
- **Page size:** 30.
- **Results link:**
  https://consensus.app/quick/?q=multi-agent+path+finding+on+grids+with+learned+or+probabilistic+predictions+of+other+agents%2C+probabilistic+collision+guarantees%2C+decentralized&utm_source=claude_desktop
- **Relevant hits:**
  - Strawn et al. 2025 (CP-Solver);
  - MAPF-World 2026;
  - Learn to Follow 2024;
  - DREAM (T-RO 2024);
  - Decentralized Master-Mind 2026;
  - VSMANC (AAAI 2025);
  - MAPF-DP (AAAI 2017);
  - Robust MAPF (JAIR 2020);
  - Safe MAPF with Time Uncertainty (JAIR 2021);
  - DHC 2021.
- **Not relevant:** most other hits are learned MAPF without guarantees.

## arXiv (arxiv.org/search HTML; export.arxiv.org is refused by the proxy)

**Queries**
- performative prediction (multi-agent / multiplayer);
- "reflexivity" performative;
- "online conformal shielding";
- interactive conformal prediction multi-agent;
- Okumura PIBT follow-ups (author search);
- "distributed local guidance";
- "temporary priority" PIBT;
- copula conformal;
- LCP conformal time series;
- STL uncontrollable agents conformal;
- conformal off-policy multi-agent;
- collaborative STL conformal;
- multi-agent reachability calibration.

The papers identified are listed in `literature_verification.md`.
Metadata comes from arXiv abstract pages.

## Crossref (api.crossref.org)

- About 30 title queries, with an 8 s gap and retry backoff (20·k s).
- No HTTP 429 was observed.
- Two empty responses were retried once after 30–90 s.
- Used for: venue/DOI resolution, and HiRiSC metadata, abstract and
  references (works/10.1088/1361-6501/ae891d).

## Not available

**Forward citations**
- Semantic Scholar, OpenAlex, Google Scholar and doi.org are outside the
  allowlist.
- The rules forbid environment changes, so none was requested.

**Publisher pages:** ijcai.org, iopscience.iop.org.

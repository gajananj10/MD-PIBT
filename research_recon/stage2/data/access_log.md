# Stage 2 access log (2026-12-21)

User-Agent for all HTTP requests: research-recon-script/0.1. Hosts used: arxiv.org (PDF and HTML search), api.crossref.org, github.com (anonymous git clone).
- export.arxiv.org was refused by the proxy. Not requested; arxiv.org HTML search was used instead.
- iopscience.iop.org was not requested. HiRiSC is subscription-licensed (Crossref licence "iop-standard"), so allowing the host would not provide the text.
- Crossref: 2 requests; 1 empty response, retried once after 20 s and succeeded. No HTTP 429.

## Full texts obtained (PDF SHA-256, first 16 hex chars)
```
3005f09a30945e46  binny.pdf
d7a4254cab0c9ff5  ccnmpc.pdf
5df81cb84d36af08  cdt.pdf
b83b84877e66b259  cspibt.pdf
8e773e79bca71f2c  dhcr_thesis.pdf
6d174b07bf156b15  dixit.pdf
b45f01efc77b55e6  huriot.pdf
d9cdb519689ec863  icp.pdf
482bdb94574a3a12  maicp.pdf
8af0354c87a4c57a  mapfworld.pdf
3d7d33946b624d8e  mirz.pdf
40a64d0546e824e0  worksmarter.pdf
```
- File-to-paper key: huriot = Huriot & Sibai; cspibt = Veerapaneni ICAPS 2024; worksmarter = Veerapaneni ICRA 2025; dixit = Dixit et al.; mapfworld = Yang et al.; dhcr_thesis = Thesis.pdf from acforvs/dhc-robust-mapf; cdt = Lekeufack et al.; binny, mirz, maicp, icp, ccnmpc = Gap 1 additions (see paper_verification.md).
- PDFs are kept in the session scratchpad only (not committed; copyright).

## arXiv lookups
| Target | Query (arxiv.org/search) | Result |
|---|---|---|
| Forecast-MAPF | earlier "all" search candidates 2409.03881, 2406.08113 | Checked via citation_title: "Multi-agent Path Finding for Mixed Autonomy Traffic Coordination" and "Valeo4Cast …". **Not Forecast-MAPF.** Query "Forecast-MAPF": no results. |
| When to Switch | "When to Switch partially observable pathfinding" (all); author "Skrynnik" | No results / not in the author listing. |
| DHC-R | "DHC robust"; "Savinov Yakovlev" | No results. |
| HiRiSC | "HiRiSC"; "sparse hypergraph communication path finding" | No match. |
| Gap 1 additions | exact titles | 2511.11567, 2611.29037, 2511.10586, 2502.06221, 2504.03293, 2310.05921 |

## Crossref
- HiRiSC: DOI 10.1088/1361-6501/ae891d, Measurement Science and Technology, issued 2026-07-23, first author Guihai Shen (Xinjiang University), licence iop-standard.
- Forecast-MAPF: DOI 10.1109/iros61738.2026.11777561, pp. 15264–15271. Authors: Junjie Shi and Jianning Chi (Northeastern University, Shenyang); Tianhao Chen (HKUST Guangzhou).

## Repositories (shallow clone, read only, nothing executed)
| Repository | Commit | Commit date | Note |
|---|---|---|---|
| Cognitive-AI-Systems/when-to-switch | 65410008281b8a2141006a19244e3cd02f3d06f1 | 2026-12-06 12:19:57 +0300 | main code |
| AIRI-Institute/when-to-switch | b70a9effa8ed34a40461a00cf6e261914bed6e1a | 2025-07-07 18:33:04 +0300 | pointer README only |
| acforvs/dhc-robust-mapf | 183804942e612187905a8946df3fa7972fdb5c91 | 2023-11-09 14:21:57 +0400 | includes Thesis.pdf |
| Kuioma/Forecast-MAPF | 628ca37d1f1082630a596377b8117e2e91a1e92a | 2026-06-21 12:25:07 +0800 | from abstract URL |
| Fibonaccirabbit/MPAF-World | – | – | HTTP 403 / clone asks for credentials: not public |
| AIRI-Institute/pogema (Stage 1 clone) | a655e6a69acc85e1f5b7449a60d9b0dab815b87e | 2024-09-18 14:08:20 +0300 | used for collision_system semantics |

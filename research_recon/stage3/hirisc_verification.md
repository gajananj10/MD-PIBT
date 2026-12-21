# Stage 3 — Task 4: HiRiSC verification

**Status: the full text was NOT obtained.** We do not reconstruct the method.
Everything below is metadata, plus the abstract deposited in Crossref,
quoted verbatim.

## 1. Bibliographic record [META: Crossref API, api.crossref.org/works/10.1088/1361-6501/ae891d]

| Field | Value |
|---|---|
| Title | "HiRiSC: hierarchical risk-shaped coordination with sparse hypergraph communication for congested multi-agent path finding" |
| Authors | Guihai Shen, Li He, Hongwei Wang, Jiacheng Yao, Yangjun Du, Wenlong Yan, Zhiyuan Li. Affiliation as deposited: Xinjiang University. |
| Journal | *Measurement Science and Technology* (IOP), ISSN 0957-0233 / 1361-6501 |
| Volume / issue / article | 37 / 29 / 296304 |
| Published | 2026-07-23 |
| DOI | 10.1088/1361-6501/ae891d |
| Licence | iop-standard (subscription), plus a TDM licence. No open-access licence is deposited. |
| Relation / preprint | None deposited |
| Cited-by (Crossref) | 0 at time of query |
| Funders (deposited) | Tianshan Youth Top Talents Program; Key R&D Program of Xinjiang |

## 2. Access attempts and limitation

1. **arXiv search** — no matching preprint found (title and keyword
   searches on arxiv.org/search, Stage 2 and Stage 3).
2. **doi.org and iopscience.iop.org** — outside the session's network
   allowlist; the proxy refuses them.
   - Crossref lists text-mining links to iopscience for both the accepted
     manuscript ("am") and the version of record ("vor").
   - The Stage 3 instructions forbid changes to environments, so we did
     **not** request an allowlist change.
   - Even with network access, the article is subscription-licensed.
     Whether the accepted manuscript is openly retrievable is [NV].
3. **No code repository** was found in the metadata. A GitHub search was
   not repeated in Stage 3 [NV].

**Consequence.** The method's algorithmic details are **unknown to us**:
- the formal properties of its "shield";
- how the "priority inheritance with backtracking" step is implemented;
- the packet-loss model;
- any safety or completeness guarantees.

Any statement beyond §3 would be reconstruction from the abstract, which
the instructions prohibit.

## 3. Deposited abstract (verbatim excerpts) [ABS via Crossref]

> "Decentralised multi-agent path finding in congested and obstacle-rich
> environments remains difficult because agents must coordinate under
> partial observation, limited bandwidth, and bounded per-step
> computation."

> "Residual conflicts are handled by a bounded execution cascade that
> combines a constant-time shield, **priority inheritance with
> backtracking-based local arbitration**, and short-horizon TE-A* repair
> under reservation constraints."

> "… maintains stable performance under bandwidth limits, **packet loss up
> to 20%**, and effective-speed and sensing heterogeneity."

What the abstract does **not** state:
- that the decentralization is a guarantee;
- a probabilistic or formal safety guarantee;
- any use of conformal prediction or calibrated uncertainty.

The word "risk" refers to "congestion risk shaping" for value shaping. We
do not infer anything further about it.

## 4. Deposited reference list [META]

There are 39 deposited references. They cover:
- classical MAPF (CBS, EECBS, CBS-budget);
- learned decentralized MAPF (DHC, PRIMAL2, SCRIMP, SACHA, EPH, MAPF-GPT,
  "Learning selective communication");
- MARL communication;
- MovingAI benchmarks;
- the social force model.

The deposited list contains:
- **no PIBT reference** (Okumura et al.), even though the abstract names
  "priority inheritance with backtracking";
- **no conformal-prediction reference**;
- **no performative-prediction reference**.

Deposited reference lists can be incomplete or truncated. This is
**not** proof that the paper does not cite PIBT [limitation].

## 5. Implications for the candidate direction [own interpretation, abstract level only]

1. **PIBT under message loss (Stage 2's secondary Gap 5).**
   - HiRiSC is a published, peer-reviewed paper (2026).
   - It combines a PIBT-like arbitration step with decentralized
     communication. It reports empirical robustness to 20% packet loss.
   - It therefore **weakens any empirical-novelty claim** of the form
     "PIBT-style arbitration under lossy communication".
   - It does **not**, from the abstract, give formal guarantees under
     loss. A formal result could remain open. That cannot be confirmed
     without the full text.
2. **Calibrated mutual prediction (primary direction).**
   - Nothing in the metadata indicates conformal or calibrated
     uncertainty.
   - HiRiSC is therefore not, as far as can be seen, a direct competitor
     on the calibration and guarantee axis.
   - It is a likely **empirical baseline**: dense grid, decentralized,
     with packet loss.
3. **Action needed before any novelty claim.** Obtain the full text
   legitimately: institutional access, an author request, or an
   accepted-manuscript copy. Then check:
   - the shield's guarantees;
   - the loss model;
   - whether PIBT's assumptions (§1 of `pibt_communication_analysis.md`)
     are relaxed.

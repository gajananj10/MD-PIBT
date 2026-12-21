"""Merge bibliographic verification results into paper_catalogue.csv.

Inputs (all produced by earlier, cached runs; this script makes NO network calls):
  paper_catalogue.csv              (built by build_catalogue.py; a pre-merge copy is kept as data/paper_catalogue_v1_premerge.csv)
  data/bib_verification.csv        (verify_bib.py: Crossref + arXiv meta)
  data/bib_followup.json           (verify_followup.py: arXiv title search + targeted Crossref title query)
Outputs:
  paper_catalogue.csv              (merged; adds columns, keeps original ones)
  data/doi_verification_status.csv (DOI status recorded separately, as requested)
"""
import csv, json, os, shutil

ROOT = os.path.join(os.path.dirname(__file__), "..")
P = lambda *a: os.path.join(ROOT, *a)

cat = list(csv.DictReader(open(P("paper_catalogue.csv"))))
if not os.path.exists(P("data", "paper_catalogue_v1_premerge.csv")):
    shutil.copy(P("paper_catalogue.csv"), P("data", "paper_catalogue_v1_premerge.csv"))
    cat = list(csv.DictReader(open(P("data", "paper_catalogue_v1_premerge.csv"))))
else:
    cat = list(csv.DictReader(open(P("data", "paper_catalogue_v1_premerge.csv"))))
bv = {r["key"]: r for r in csv.DictReader(open(P("data", "bib_verification.csv")))}
fu = json.load(open(P("data", "bib_followup.json")))

# Manual decisions after inspecting cached Crossref candidates (each documented in references.md).
MANUAL_DOI = {
    "honig2019adg": ("10.1109/lra.2019.2894217", "IEEE Robotics and Automation Letters", "2019",
                     "Wolfgang Hönig; Scott Kiesel; Andrew Tinka; Joseph W. Durham; Nora Ayanian",
                     "Crossref title sim 1.0; automatic author check failed on diacritic (Crossref 'Honig'); accepted after manual review; authors also match the full-text PDF header"),
    "saboia2022achord": ("10.1109/lra.2022.3193240", "IEEE Robotics and Automation Letters", "2022",
                         "Saboia; Clark; Thangavelu; Edlund; Otsu; ... (Crossref family names only, first 5 shown)",
                         "Crossref title sim 1.0; automatic first-author check failed (catalogue 'Saboia da Silva' vs Crossref family 'Saboia'); accepted after manual review"),
    "li2021rhcr": ("10.1609/aaai.v35i13.17344", "Proceedings of the AAAI Conference on Artificial Intelligence", "2021",
                   "Jiaoyang Li; Andrew Tinka; Scott Kiesel; Joseph W. Durham; T. K. Satish Kumar; Sven Koenig (family names verified via Crossref title query; given names per arXiv 2005.07371)",
                   "bibliographic query matched a wrong record; targeted title query returned the AAAI record; Crossref also lists a same-title AAMAS 2020 record (10.65109/pckl2695), likely the extended abstract - not verified"),
}
# Top-15 full texts inspected (source of the copy read).
FULLTEXT = {
    "damani2021primal2": "arXiv 2010.08184v3", "ma2021dcc": "arXiv 2109.05413v2",
    "skrynnik2024follower": "official AAAI PDF (ojs.aaai.org) + arXiv v1", "skrynnik2024matslp": "arXiv 2312.15908v1",
    "andreychuk2025mapfgpt": "arXiv 2409.00134v5", "atzmon2020robust": "official JAIR PDF",
    "shahar2021safe": "official JAIR PDF + NSF PAR copy", "honig2019adg": "author-hosted PDF (whoenig.github.io)",
    "kondo2024rmader": "arXiv 2303.06222v6", "senbaslar2024dream": "arXiv 2307.15887v2",
    "zhu2021interaction": "arXiv 2102.05382v2", "strawn2025cpsolver": "arXiv 2507.22282v1",
    "lindemann2023conformal": "arXiv 2210.10254v2", "chivagil2025predictability": "arXiv 2411.06223v2",
    "grover2023deadlock": "arXiv 2206.01781v1",
}
NOTES = {
    "stern2019": "Crossref issued year 2021 (OJS back-catalogue record); event year 2019 is confirmed by the full-text reference list of PRIMAL2 ('Proc. of SoCS, pp. 151-158, 2019').",
    "grover2023deadlock": "Crossref issued year 2022 (online); volume/issue 42(6) 2023 from web snippet only - NOT verified.",
    "senbaslar2024dream": "Crossref first-author string garbled ('Baskn'); PDF: Baskın Şenbaşlar. Crossref issued year 2025.",
    "chivagil2025predictability": "DOI prefix 10.65109 (AAMAS proceedings record in Crossref) - unusual prefix, manual check recommended.",
    "okumura2024lacam3": "DOI prefix 10.65109 (AAMAS proceedings record in Crossref) - manual check recommended.",
    "skrynnik2025pogema": "No Crossref record (ICLR papers usually have no DOI); venue ICLR 2025 per Consensus record only - NOT verified.",
    "dixit2023adaptive": "No Crossref match; venue L4DC per Consensus record only (PMLR, typically no DOI) - NOT verified.",
}

def fu_arxiv(k):
    h = (fu.get(k) or {}).get("arxiv_hits") or []
    if h and h[0].get("title"):
        return h[0]
    return None

out, status_rows = [], []
for r in cat:
    k = r["key"]; b = bv.get(k, {}); o = dict(r)
    doi = cr_venue = cr_year = cr_auth = ""; st = ""; note = NOTES.get(k, "")
    if k in MANUAL_DOI:
        doi, cr_venue, cr_year, cr_auth, why = MANUAL_DOI[k]; st = "Crossref - accepted after manual review"; note = (note + " " + why).strip()
    elif b.get("crossref_accepted") == "True":
        doi, cr_venue, cr_year, cr_auth = b["doi"], b["crossref_container"], b["crossref_year"], b["crossref_authors"]
        st = "Crossref - automatic match (title sim >= 0.92 and first-author family match)"
    elif b:
        st = f"No acceptable Crossref match (best title sim {b.get('crossref_sim','')})"
    else:
        st = "Not queried"
    ax_id = b.get("arxiv_id", ""); ax_auth = b.get("arxiv_authors", ""); ax_date = b.get("arxiv_date", ""); ax_src = "arXiv abs page meta" if ax_id else ""
    h = fu_arxiv(k)
    if not ax_id and h and h["title"].lower().strip(" .") == r["title"].lower().strip(" ."):
        ax_id, ax_auth, ax_date, ax_src = h["id"], "; ".join(h["authors"]), h["date"], "arXiv title search + abs page meta (exact title match)"
    elif not ax_id and h:
        ax_src = f"arXiv title search: closest hit {h['id']} '{h['title'][:60]}' (title not identical - check manually)"
        if h["title"].lower().startswith(r["title"].lower()[:40]): ax_id, ax_auth, ax_date = h["id"], "; ".join(h["authors"]), h["date"]
    # authors: prefer Crossref, then arXiv, else keep (unverified) catalogue string
    if cr_auth:
        o["authors"] = cr_auth; auth_src = "Crossref" if k not in MANUAL_DOI else "Crossref (manual review)"
    elif ax_auth:
        o["authors"] = ax_auth; auth_src = "arXiv metadata"
    else:
        auth_src = "Consensus record - NOT verified"
    o["doi"] = doi
    o["doi_status"] = st
    o["venue_crossref"] = cr_venue
    o["year_crossref"] = cr_year
    o["year_or_venue_discrepancy"] = ("yes: catalogue " + r["year"] + " vs Crossref " + cr_year) if cr_year and cr_year != r["year"] else ""
    o["arxiv_id"] = ax_id
    o["arxiv_first_version_date"] = ax_date
    o["arxiv_source"] = ax_src
    o["authors_source"] = auth_src
    o["full_text_inspected"] = FULLTEXT.get(k, "no")
    o["contribution_claim_class"] = "Full-text verified (see top_15_technical_analysis.md)" if k in FULLTEXT else "Abstract verified (Consensus abstract summary; one-line paraphrase)"
    if not doi and not ax_id:
        o["preprint"] = o["preprint"]
    if ax_id and not doi:
        o["preprint"] = "yes (arXiv; no peer-reviewed venue verified)" if r["preprint"] != "no" or not r["venue_per_record"] or r["venue_per_record"] == "arXiv" else r["preprint"] + " (venue per Consensus record; DOI not found)"
    if doi:
        o["official_url"] = "https://doi.org/" + doi
    elif ax_id:
        o["official_url"] = "https://arxiv.org/abs/" + ax_id
    o["bib_notes"] = note
    o["verification"] = "FIRST PASS (superseded by doi_status/authors_source): " + r["verification"]
    out.append(o)
    status_rows.append({"key": k, "title": r["title"], "doi": doi, "doi_status": st,
                        "crossref_title_similarity": b.get("crossref_sim", ""), "crossref_year": cr_year,
                        "crossref_venue": cr_venue, "arxiv_id": ax_id, "notes": note})

cols = list(out[0].keys())
with open(P("paper_catalogue.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
with open(P("data", "doi_verification_status.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(status_rows[0].keys())); w.writeheader(); w.writerows(status_rows)
import collections
print(collections.Counter(r["doi_status"][:40] for r in status_rows))
print("with arXiv id:", sum(1 for r in status_rows if r["arxiv_id"]), " neither DOI nor arXiv:", [r["key"] for r in status_rows if not r["doi"] and not r["arxiv_id"]])

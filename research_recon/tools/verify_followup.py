"""Follow-up bibliographic lookups (cached, backoff via verify_bib.get).
1) arXiv title search for preprints without an arXiv id; 2) targeted Crossref title queries."""
import sys, os, re, json, time, urllib.parse, html
sys.path.insert(0, os.path.dirname(__file__))
from verify_bib import get
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "bib_followup.json")
arxiv_q = {
 "sagirova2025srmt": "SRMT: Shared Memory for Multi-agent Lifelong Pathfinding",
 "vyaltsev2026mastermind": "Decentralized Master-Mind: Joint Action Refinement through Iterative Intent Denoising",
 "vyaltsev2026learncomm": "Learning to Communicate Locally for Large-Scale Multi-Agent Pathfinding",
 "parimi2026belief": "Belief-Aware Multi-Agent Path Finding under Map Uncertainty",
 "lee2025mcswarm": "MC-Swarm: Minimal-Communication Multi-Agent Trajectory Planning",
 "wang2025survey": "Where Paths Collide: A Comprehensive Survey of Classic and Learning-Based Multi-Agent Pathfinding",
 "skrynnik2025pogema": "POGEMA: A Benchmark Platform for Cooperative Multi-Agent Pathfinding",
 "li2021rhcr": "Lifelong Multi-Agent Path Finding in Large-Scale Warehouses",
 "dixit2023adaptive": "Adaptive Conformal Prediction for Motion Planning among Dynamic Agents",
 "senbaslar2024dream": "DREAM: Decentralized Real-time Asynchronous Probabilistic Trajectory Planning",
}
res = {}
for k, t in arxiv_q.items():
    url = "https://arxiv.org/search/?" + urllib.parse.urlencode({"query": t, "searchtype": "title"})
    page = get(url, "arxiv.org") or ""
    hits = []
    for m in re.finditer(r'arxiv\.org/abs/(\d{4}\.\d{4,5})', page):
        if m.group(1) not in [h["id"] for h in hits]: hits.append({"id": m.group(1)})
    for h in hits[:2]:
        meta = get("https://arxiv.org/abs/" + h["id"], "arxiv.org") or ""
        h["title"] = html.unescape((re.search(r'citation_title" content="([^"]*)', meta) or [None, ""])[1])
        h["authors"] = [html.unescape(a) for a in re.findall(r'citation_author" content="([^"]*)', meta)]
        h["date"] = (re.search(r'citation_date" content="([^"]*)', meta) or [None, ""])[1]
        time.sleep(2)
    res[k] = {"query": t, "arxiv_hits": hits[:2]}
    time.sleep(2)
# targeted Crossref (title field) for RHCR
q = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.title": "Lifelong Multi-Agent Path Finding in Large-Scale Warehouses", "query.author": "Li Koenig", "rows": 5, "select": "DOI,title,author,container-title,issued"})
d = get(q, "api.crossref.org")
try:
    res["li2021rhcr"]["crossref_title_query"] = [{"DOI": i.get("DOI"), "title": i.get("title"), "authors": [a.get("family") for a in i.get("author", [])], "container": i.get("container-title"), "issued": i.get("issued")} for i in json.loads(d)["message"]["items"]]
except Exception as e:
    res["li2021rhcr"]["crossref_title_query"] = f"failed: {e}"
json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False)[:6000])

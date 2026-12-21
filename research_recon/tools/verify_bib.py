"""Verify catalogue entries against Crossref (title match) and arXiv abstract pages (citation_* meta tags).
Writes data/bib_verification.csv. A Crossref record is accepted only if the normalised title similarity >= 0.92
and the record's first-author family name matches the catalogue's first author (when the catalogue name is Latin)."""
import csv, json, os, re, time, html, difflib, urllib.request, urllib.parse
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..")
UA = {"User-Agent": "research-recon-script/0.1"}

import hashlib, urllib.error
CACHE = os.path.join(ROOT, "data", "http_cache"); os.makedirs(CACHE, exist_ok=True)
LOG = open(os.path.join(ROOT, "data", "http_log.txt"), "a")
STOP = {"crossref": False}   # circuit breaker: set after a 429 survives the full backoff schedule

def get(url, host_key, max_tries=4, base=2.0):
    """Cached GET. On HTTP 429/503: honour Retry-After if given, else exponential backoff (2, 4, 8, 16 s).
    If still throttled after max_tries, trip the circuit breaker for that host (no further requests)."""
    fn = os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest() + ".txt")
    if os.path.exists(fn):
        return open(fn, encoding="utf-8").read()
    if STOP.get(host_key):
        raise RuntimeError("circuit breaker open for " + host_key)
    for k in range(max_tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                body = r.read().decode("utf-8", "replace")
            open(fn, "w", encoding="utf-8").write(body)
            LOG.write(f"{time.strftime('%H:%M:%S')} 200 {url}\n"); LOG.flush()
            return body
        except urllib.error.HTTPError as e:
            LOG.write(f"{time.strftime('%H:%M:%S')} {e.code} {url}\n"); LOG.flush()
            if e.code in (429, 503):
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else base * 2 ** k
                time.sleep(min(wait, 60)); continue
            raise
    STOP[host_key] = True
    raise RuntimeError(f"{host_key} still throttled after {max_tries} tries; circuit breaker opened")

norm = lambda s: re.sub(r"[^a-z0-9]+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or "")).lower().replace("$_2$", "2")).strip()

def crossref(title, author_hint):
    q = urllib.parse.urlencode({"query.bibliographic": title + " " + author_hint, "rows": 5,
                                "select": "DOI,title,author,container-title,issued,type"})
    items = json.loads(get("https://api.crossref.org/works?" + q, "crossref"))["message"]["items"]
    best = None
    for it in items:
        t = (it.get("title") or [""])[0]
        sim = difflib.SequenceMatcher(None, norm(t), norm(title)).ratio()
        if best is None or sim > best[0]:
            best = (sim, it)
    return best

def arxiv_meta(aid):
    page = get(f"https://arxiv.org/abs/{aid}", "arxiv")
    title = re.search(r'<meta name="citation_title" content="([^"]+)"', page)
    authors = re.findall(r'<meta name="citation_author" content="([^"]+)"', page)
    date = re.search(r'<meta name="citation_date" content="([^"]+)"', page)
    return (html.unescape(title.group(1)) if title else ""), [html.unescape(a) for a in authors], (date.group(1) if date else "")

rows = list(csv.DictReader(open(os.path.join(ROOT, "paper_catalogue.csv"))))
out = []
for r in rows:
    first = r["authors"].split(";")[0].split(" (")[0].replace(" et al.", "").strip()
    fam = first.split()[-1] if re.match(r"^[A-Za-z]", first) else ""
    rec = {"key": r["key"], "catalogue_title": r["title"]}
    try:
        sim, it = crossref(r["title"], fam)
        cr_first = ((it.get("author") or [{}])[0]).get("family", "")
        ok = sim >= 0.92 and (not fam or norm(cr_first) == norm(fam) or norm(fam) in norm(cr_first))
        rec.update(crossref_sim=round(sim, 3), crossref_accepted=ok, doi=it.get("DOI", "") if ok else "",
                   crossref_title=(it.get("title") or [""])[0], crossref_container=(it.get("container-title") or [""])[0],
                   crossref_year=(it.get("issued", {}).get("date-parts") or [[None]])[0][0], crossref_type=it.get("type", ""),
                   crossref_authors="; ".join(f"{a.get('given','')} {a.get('family','')}".strip() for a in it.get("author", [])))
    except Exception as e:
        rec.update(crossref_error=str(e)[:120])
    m = re.search(r"arXiv:(\d{4}\.\d{4,5})", r["identifier"]) or re.search(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", r["official_url"])
    if m:
        try:
            t, a, d = arxiv_meta(m.group(1))
            rec.update(arxiv_id=m.group(1), arxiv_title=t, arxiv_authors="; ".join(a), arxiv_date=d,
                       arxiv_title_match=round(difflib.SequenceMatcher(None, norm(t), norm(r["title"])).ratio(), 3))
        except Exception as e:
            rec.update(arxiv_error=str(e)[:100])
    out.append(rec); print(r["key"], rec.get("crossref_accepted"), rec.get("doi"), rec.get("arxiv_title_match", ""), flush=True)
    time.sleep(2.0)   # polite fixed spacing between catalogue rows
keys = sorted({k for o in out for k in o}, key=lambda k: (k != "key", k))
with open(os.path.join(ROOT, "data", "bib_verification.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out)

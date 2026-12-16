"""Fetchers for each job board. Each returns a list of normalized job dicts:
id, company, title, location, workplace, url, apply_url, posted, salary, description, source
"""
import html
import json
import re
import urllib.parse
import urllib.request

UA = {"User-Agent": "job-agent/0.1"}


def get_json(url, data=None, headers=None):
    h = dict(UA, **(headers or {}))
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def strip_html(s):
    s = html.unescape(s or "")
    s = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


def ashby(company):
    d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{company['slug']}?includeCompensation=true")
    out = []
    for j in d.get("jobs", []):
        if not j.get("isListed", True):
            continue
        locs = [j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
        comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
        out.append({
            "id": f"ashby:{company['slug']}:{j['id']}", "company": company["name"],
            "title": j.get("title", ""), "location": " | ".join(l for l in locs if l),
            "workplace": (j.get("workplaceType") or ("Remote" if j.get("isRemote") else "")),
            "url": j.get("jobUrl"), "apply_url": j.get("applyUrl"),
            "posted": (j.get("publishedAt") or "")[:10], "salary": comp,
            "description": j.get("descriptionPlain") or strip_html(j.get("descriptionHtml")),
            "source": "ashby", "department": j.get("department") or "",
        })
    return out


def greenhouse(company):
    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{company['slug']}/jobs?content=true")
    out = []
    for j in d.get("jobs", []):
        wp = ""
        for m in j.get("metadata") or []:
            if "location type" in (m.get("name") or "").lower() or "workplace" in (m.get("name") or "").lower():
                wp = str(m.get("value") or "")
        out.append({
            "id": f"greenhouse:{company['slug']}:{j['id']}", "company": company["name"],
            "title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""),
            "workplace": wp, "url": j.get("absolute_url"), "apply_url": j.get("absolute_url"),
            "posted": (j.get("first_published") or j.get("updated_at") or "")[:10], "salary": "",
            "description": strip_html(j.get("content")), "source": "greenhouse",
            "department": ((j.get("departments") or [{}])[0] or {}).get("name") or "",
        })
    return out


def lever(company):
    d = get_json(f"https://api.lever.co/v0/postings/{company['slug']}?mode=json")
    out = []
    for j in d:
        cat = j.get("categories") or {}
        sal = j.get("salaryRange") or {}
        salary = f"{sal.get('currency','')} {sal.get('min','')}–{sal.get('max','')}".strip() if sal else ""
        lists = "\n\n".join(f"{l.get('text','')}\n{strip_html(l.get('content'))}" for l in j.get("lists") or [])
        desc = "\n\n".join(x for x in [j.get("descriptionPlain"), lists, j.get("additionalPlain")] if x)
        import datetime as _dt
        posted = _dt.datetime.utcfromtimestamp(j["createdAt"] / 1000).strftime("%Y-%m-%d") if j.get("createdAt") else ""
        out.append({
            "id": f"lever:{company['slug']}:{j['id']}", "company": company["name"],
            "title": j.get("text", ""), "location": " | ".join(cat.get("allLocations") or [cat.get("location") or ""]),
            "workplace": j.get("workplaceType") or "", "url": j.get("hostedUrl"), "apply_url": j.get("applyUrl"),
            "posted": posted, "salary": salary, "description": desc, "source": "lever",
        })
    return out


def amazon_queries():
    """Search Amazon for the role titles in config/search.yaml (the longer, more specific ones first)."""
    from pathlib import Path
    import yaml
    cfg = yaml.safe_load((Path(__file__).resolve().parents[2] / "config/search.yaml").read_text())
    titles = [t.strip() for t in cfg.get("title_include", []) if len(t.strip()) > 6]
    return sorted(set(titles), key=len, reverse=True)[:12]


def amazon(company):
    from datetime import datetime
    seen, out = set(), []
    for country in ("CAN", "USA"):
        for q in amazon_queries():
            url = ("https://www.amazon.jobs/en/search.json?" + urllib.parse.urlencode({
                "base_query": q, "country": country, "result_limit": 100, "sort": "recent"}))
            try:
                d = get_json(url)
            except Exception:
                continue
            for j in d.get("jobs", []):
                if j["id"] in seen:
                    continue
                seen.add(j["id"])
                try:
                    posted = datetime.strptime(j.get("posted_date", ""), "%B %d, %Y").strftime("%Y-%m-%d")
                except ValueError:
                    posted = ""
                desc = "\n\n".join([strip_html(j.get("description")),
                                    "BASIC QUALIFICATIONS\n" + strip_html(j.get("basic_qualifications")),
                                    "PREFERRED QUALIFICATIONS\n" + strip_html(j.get("preferred_qualifications"))])
                out.append({
                    "id": f"amazon:{j['id']}", "company": "Amazon", "title": j.get("title", ""),
                    "location": j.get("normalized_location") or j.get("location", ""), "workplace": "",
                    "url": "https://www.amazon.jobs" + j.get("job_path", ""), "apply_url": j.get("url_next_step"),
                    "posted": posted, "salary": "", "description": desc, "source": "amazon",
                })
    return out


FETCHERS = {"ashby": ashby, "greenhouse": greenhouse, "lever": lever, "amazon": amazon}

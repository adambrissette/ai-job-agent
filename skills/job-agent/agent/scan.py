"""Daily scan: pull every company's postings, apply the free filter, remember what's new.

    python -m agent.scan            # all companies
    python -m agent.scan --only Cohere,Waabi
Writes data/jobs.json (jobs passing the filter) and data/seen.json (every job id ever seen).
"""
import argparse
import concurrent.futures as cf
import json
import re
from datetime import date
from pathlib import Path

import yaml

from agent.sources import FETCHERS

from agent.settings import HOME as ROOT
DATA = ROOT / "data"


def load_yaml(p):
    return yaml.safe_load((ROOT / p).read_text())


def has_any(text, words):
    t = text.lower()
    return next((w for w in words if w in t), None)


def years_required(desc):
    nums = [int(n) for n in re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs)", desc.lower())]
    nums = [n for n in nums if 0 < n < 20]
    return min(nums) if nums else None


def salary_max(text):
    """Return (max_amount, currency) from text like 'CA$95K – CA$115K' or '$120,000 - $150,000'."""
    if not text:
        return None
    t = text.replace(",", "")
    cur = "CAD" if re.search(r"ca\$|cad|c\$", t, re.I) else "USD"
    amts = []
    for n, k in re.findall(r"\$\s?(\d{2,7}(?:\.\d+)?)\s?(k)?", t, re.I):
        v = float(n) * (1000 if k else 1)
        if 20000 <= v <= 2000000:
            amts.append(v)
    return (max(amts), cur) if amts else None


def location_ok(loc, excl):
    if not loc.strip():
        return True
    parts = [p.strip().lower() for p in re.split(r"[|;/]", loc) if p.strip()]
    # a bare "Remote" says nothing about the country, so judge by the other places listed
    real = [p for p in parts if p not in ("remote", "hybrid", "anywhere")] or parts
    # keep if any listed location is not outside North America
    return any(not has_any(" " + p, excl) for p in real)


def area(job):
    """Where the job is, relative to where you live (profile/settings.yaml)."""
    from agent.settings import settings
    L = settings().get("location", {})
    loc = job["location"].lower()
    wp = (job.get("workplace") or "").lower()
    remote = "remote" in wp or "remote" in loc
    home = L.get("home_country", "")
    if any(k in loc for k in L.get("near_keywords", [])):
        return L.get("near_label", "Near me")
    if remote and any(k in loc for k in L.get("home_country_keywords", [])):
        return f"Remote ({home})"
    hub = (L.get("hub_city") or "").lower()
    if hub and hub in loc:
        return L["hub_city"] + (" (hybrid)" if "hybrid" in wp else "")
    if any(k in loc for k in L.get("home_country_keywords", [])):
        return f"Elsewhere in {home}"
    if remote:
        return "Remote (US)" if re.search(r"\bus\b|united states|usa|u\.s\.", loc) or loc.strip() in ("remote", "") else "Remote"
    return "United States" if loc else "Unknown"


def check(job, cfg):
    title = job["title"]
    if not has_any(title, cfg["title_include"]):
        return "title"
    bad = has_any(" " + title + " ", cfg["title_exclude"])
    if bad:
        return f"seniority ({bad.strip()})"
    if not location_ok(job["location"], cfg["location_exclude"]):
        return "location"
    bad = has_any(job["description"], cfg["description_exclude"])
    if bad:
        return f"citizenship/clearance ({bad})"
    yrs = years_required(job["description"])
    if yrs is not None and yrs > cfg["max_years_required"]:
        return f"experience ({yrs}+ yrs)"
    sal = salary_max(job["salary"]) or salary_max(job["description"][-3000:])
    if sal:
        amt, cur = sal
        floor = cfg["min_salary_cad"] if cur == "CAD" else cfg["min_salary_usd"]
        if amt < floor:
            return f"pay (max {cur} {amt:,.0f})"
    job["years_required"] = yrs
    job["area"] = area(job)
    return None


def dedupe(kept, prev, decided):
    """Fold repeat postings (same company and title, different city or requisition) into one job.

    The kept job is the one you already acted on or that was already screened, so its score and your
    decision carry over; the others are listed under `also_at` with their location and link.
    """
    norm = lambda t: re.sub(r"\s+", " ", t.lower()).strip()
    groups = {}
    for j in kept:
        groups.setdefault((j["company"], norm(j["title"])), []).append(j)
    out, folded = [], 0
    for group in groups.values():
        if len(group) == 1:
            out.append(group[0])
            continue
        def rank(j):
            return (j["id"] not in decided, "screen" not in prev.get(j["id"], {}) and "screen" not in j,
                    j["id"] not in prev, j.get("posted") or "9999", j["id"])
        group.sort(key=rank)
        main, rest = group[0], group[1:]
        out += [o for o in rest if o["id"] in decided]          # postings you acted on stay as their own cards
        rest = [o for o in rest if o["id"] not in decided]
        if rest:
            main["also_at"] = [{"id": o["id"], "location": o["location"], "area": o.get("area", ""),
                                "url": o.get("url")} for o in rest]
        out.append(main)
        folded += len(rest)
    return out, folded


def log_run(day, info):
    """Add this run's results to data/runs/<day>.json (several runs in a day are merged)."""
    p = DATA / "runs" / f"{day}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    log = json.loads(p.read_text()) if p.exists() else {"date": day, "new": [], "closed": [], "screened": []}
    for k in ("new", "closed", "screened"):
        have = {x if isinstance(x, str) else x["id"] for x in log.get(k, [])}
        log[k] = log.get(k, []) + [x for x in info.pop(k, []) if (x if isinstance(x, str) else x["id"]) not in have]
    if "cost_usd" in info:
        info["cost_usd"] = round(log.get("cost_usd", 0) + info["cost_usd"], 4)
    log.update(info)
    p.write_text(json.dumps(log, indent=1, ensure_ascii=False))


def fetch(company):
    fn = FETCHERS[company.get("source") or company["ats"]]
    try:
        return company["name"], fn(company), None
    except Exception as e:
        return company["name"], [], str(e)[:120]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated company names")
    args = ap.parse_args()

    cfg = load_yaml("config/search.yaml")
    comps = load_yaml("config/companies.yaml")
    companies = list(comps["companies"]) + [c for c in comps.get("check_by_hand", []) if c.get("source")]
    if args.only:
        want = {n.strip().lower() for n in args.only.split(",")}
        companies = [c for c in companies if c["name"].lower() in want]

    DATA.mkdir(exist_ok=True)
    seen_p, jobs_p = DATA / "seen.json", DATA / "jobs.json"
    seen = json.loads(seen_p.read_text()) if seen_p.exists() else {}
    prev = {j["id"]: j for j in json.loads(jobs_p.read_text())} if jobs_p.exists() else {}
    today = date.today().isoformat()

    total, reasons, kept, errors, failed = 0, {}, [], [], set()
    with cf.ThreadPoolExecutor(10) as ex:
        for name, jobs, err in ex.map(fetch, companies):
            if err:
                errors.append(f"{name}: {err}")
                failed.add(name)
            for j in jobs:
                total += 1
                why = check(j, cfg)
                key = (why or "kept").split(" (")[0]
                reasons[key] = reasons.get(key, 0) + 1
                if why:
                    continue
                j["first_seen"] = seen.get(j["id"], today)
                old = prev.get(j["id"], {})
                for k in ("status", "screen", "tailored"):   # keep work already done on this job
                    if k in old:
                        j[k] = old[k]
                j.setdefault("status", "new")
                kept.append(j)
            for j in jobs:
                seen.setdefault(j["id"], today)

    dec_p = DATA / "decisions.json"
    decided = json.loads(dec_p.read_text()) if dec_p.exists() else {}
    kept, folded = dedupe(kept, prev, decided)
    folded_ids = {o["id"] for j in kept for o in j.get("also_at", [])}

    # Jobs that were in the last scan but not this one
    kept_ids = {j["id"] for j in kept}
    removed = []
    for jid, old in prev.items():
        if jid in kept_ids or jid in folded_ids:     # still live (maybe folded into another posting)
            continue
        if old["company"] in failed:          # board didn't load today: keep the job, don't call it closed
            kept.append(old)
        elif jid in decided or old.get("closed"):   # you picked/applied/skipped it: keep it, marked closed
            if not old.get("closed"):
                old["closed"] = today
                removed.append(old)
            kept.append(old)
        else:
            removed.append(old)

    kept.sort(key=lambda j: (j["posted"] or ""), reverse=True)
    jobs_p.write_text(json.dumps(kept, indent=1, ensure_ascii=False))
    seen_p.write_text(json.dumps(seen, indent=0))

    new_ids = [j["id"] for j in kept if j["id"] not in prev and not j.get("closed")]
    brief = lambda j: {"id": j["id"], "company": j["company"], "title": j["title"], "area": j.get("area", ""),
                       "url": j.get("url"), "fit": (j.get("screen") or {}).get("fit"),
                       "verdict": (j.get("screen") or {}).get("verdict"),
                       "yours": (decided.get(j["id"]) or {}).get("status")}
    log_run(today, {
        "companies": len(companies), "postings": total, "passed_filter": len(kept),
        "new": new_ids, "closed": [brief(j) for j in removed], "errors": errors,
    })

    new_today = len(new_ids)
    print(f"Scanned {len(companies)} companies, {total} postings.")
    print("Filter results:", ", ".join(f"{k}: {v}" for k, v in sorted(reasons.items(), key=lambda x: -x[1])))
    print(f"{len(kept)} jobs passed ({new_today} first seen today, {folded} repeat postings folded in) -> data/jobs.json")
    for e in errors:
        print("ERROR", e)


if __name__ == "__main__":
    main()

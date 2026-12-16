"""Print work waiting for Claude, as JSON.

    python -m agent.pending screen [--limit 40]   new jobs that need a fit score
    python -m agent.pending picked                picked jobs that need a tailored application
    python -m agent.pending status                counts, for a quick summary
"""
import argparse
import json
import sys

from agent.settings import HOME

JOBS = HOME / "data/jobs.json"
DECISIONS = HOME / "data/decisions.json"


def load():
    jobs = json.loads(JOBS.read_text(encoding="utf-8")) if JOBS.exists() else []
    dec = json.loads(DECISIONS.read_text(encoding="utf-8")) if DECISIONS.exists() else {}
    return jobs, dec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["screen", "picked", "status"])
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--chars", type=int, default=1800, help="description characters per job when screening")
    a = ap.parse_args()
    jobs, dec = load()
    if a.what == "status":
        from agent.render import OUT, safe
        st = lambda j: (dec.get(j["id"]) or {}).get("status", "new")
        print(json.dumps({
            "jobs_passed_filter": len(jobs),
            "need_screening": sum("screen" not in j for j in jobs),
            "worth_a_look": sum(1 for j in jobs if (j.get("screen") or {}).get("verdict") in ("apply", "maybe") and st(j) == "new"),
            "picked_not_tailored": sum(1 for j in jobs if st(j) == "picked" and not (OUT / f"{safe(j['id'])}.md").exists()),
            "applied": sum(st(j) == "applied" for j in jobs),
        }, indent=1))
        return
    if a.what == "screen":
        todo = [j for j in jobs if "screen" not in j and not j.get("closed")]
        todo.sort(key=lambda j: j.get("posted") or "", reverse=True)
        out = [{k: j.get(k) for k in ("id", "company", "title", "location", "workplace", "area", "salary", "posted")}
               | {"description": (j.get("description") or "")[:a.chars]} for j in todo[:a.limit]]
        print(f"# {len(todo)} jobs need screening; showing {len(out)}", file=sys.stderr)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    from agent.questions import get_questions
    from agent.render import OUT, safe
    out = []
    for j in jobs:
        if (dec.get(j["id"]) or {}).get("status") != "picked" or (OUT / f"{safe(j['id'])}.md").exists():
            continue
        qs, src = get_questions(j)
        out.append({k: j.get(k) for k in ("id", "company", "title", "location", "salary", "url")}
                   | {"description": (j.get("description") or "")[:12000], "form_questions": qs, "questions_source": src})
    print(f"# {len(out)} picked jobs need tailoring", file=sys.stderr)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

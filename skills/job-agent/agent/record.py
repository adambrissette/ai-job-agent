"""Save Claude's work. Reads JSON from a file (or stdin with -).

    python -m agent.record screen results.json
        results.json: a list of {"id", "fit", "track", "verdict", "level", "work_setup", "pay",
                                 "summary", "why_fit": [...], "gaps": [...]}
    python -m agent.record tailor <job_id> application.json
        application.json: {"summary", "skills": [...], "experience": [entries], "projects": [entries],
                           "answers": [{"question", "answer", "note"}], "cover_letter", "outreach",
                           "changes": [...]}; an entry is {"title","org","location","dates","bullets":[...]}
"""
import argparse
import json
import sys
from datetime import date

from agent.settings import HOME

JOBS = HOME / "data/jobs.json"


def read(path):
    return json.loads(sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read())


def screen(path):
    from agent.scan import log_run
    results = read(path)
    jobs = json.loads(JOBS.read_text(encoding="utf-8"))
    by_id = {j["id"]: j for j in jobs}
    keys = ("fit", "track", "verdict", "level", "work_setup", "pay", "summary", "why_fit", "gaps")
    saved = []
    for r in results:
        j = by_id.get(r.get("id"))
        if not j:
            print(f"  unknown job id, skipped: {r.get('id')}")
            continue
        s = {k: r.get(k) for k in keys}
        s["fit"] = int(s["fit"] or 0)
        s["verdict"] = s["verdict"] if s["verdict"] in ("apply", "maybe", "skip") else "maybe"
        s["why_fit"] = s["why_fit"] or []
        s["gaps"] = s["gaps"] or []
        s["track"] = s["track"] or ""
        j["screen"] = s
        saved.append(j)
    JOBS.write_text(json.dumps(jobs, indent=1, ensure_ascii=False), encoding="utf-8")
    log_run(date.today().isoformat(), {"screened": [
        {"id": j["id"], "company": j["company"], "title": j["title"], "area": j.get("area", ""), "url": j.get("url"),
         "fit": j["screen"]["fit"], "verdict": j["screen"]["verdict"]} for j in saved]})
    left = sum("screen" not in j and not j.get("closed") for j in jobs)
    print(f"Saved {len(saved)} screenings. {left} jobs still need screening.")


def tailor(job_id, path):
    from agent.render import OUT, Tailored, markdown, resume_html, safe, to_pdf
    jobs = {j["id"]: j for j in json.loads(JOBS.read_text(encoding="utf-8"))}
    if job_id not in jobs:
        raise SystemExit(f"Unknown job id: {job_id}")
    t = Tailored.model_validate(read(path))
    OUT.mkdir(parents=True, exist_ok=True)
    from agent.questions import get_questions
    _, source = get_questions(jobs[job_id])
    base = OUT / safe(job_id)
    base.with_suffix(".md").write_text(markdown(jobs[job_id], t, source), encoding="utf-8")
    base.with_suffix(".html").write_text(resume_html(t), encoding="utf-8")
    pdf = to_pdf(base.with_suffix(".html"))
    print(f"Saved {base.with_suffix('.md')}")
    print(f"Resume PDF: {pdf}" if pdf else f"Resume (open in a browser and Print > Save as PDF): {base.with_suffix('.html')}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("screen"); s.add_argument("file")
    t = sub.add_parser("tailor"); t.add_argument("job_id"); t.add_argument("file")
    a = ap.parse_args()
    screen(a.file) if a.cmd == "screen" else tailor(a.job_id, a.file)


if __name__ == "__main__":
    main()

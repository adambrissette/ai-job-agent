"""Tailor applications with Claude Opus, only for jobs you picked on the dashboard.

    python -m agent.tailor            # every picked job not tailored yet
For each job writes data/tailored/<job>.md (resume + answers, shown on the dashboard)
and data/tailored/<job>.html (the resume, ready to print), plus a PDF when Playwright is installed.
Needs ANTHROPIC_API_KEY. Runs on GitHub automatically after you Sync picks.
"""
import html
import json
from pathlib import Path

import anthropic
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "data/jobs.json"
DECISIONS = ROOT / "data/decisions.json"
OUT = ROOT / "data/tailored"
MODEL = "claude-opus-5-5"

INSTRUCTIONS = """You tailor job applications for one candidate, described in the master profile below.
For the job posting you are given, write a one-page resume and short application answers.

Hard rules:
- Use only facts in the master profile. Never add a skill, tool, employer, title, date, number or result
  that is not there. You may reword, reorder, combine, cut and choose emphasis freely.
- Frame real experience in the language of the posting (e.g. commissioning work -> "deployed and brought up
  production systems at customer sites") as long as it stays true. Strong, confident framing is wanted;
  invention is not.
- It must fit on one page: summary, 3-4 skills lines, education, 3-4 experience entries with 2-3 bullets
  each, and 1-2 projects with 1-2 bullets each.
  Pick the entries and bullets most relevant to this posting; leave out the rest.
- Bullets start with a strong verb, past tense for past roles, and stay under about 25 words.
- Keep contact details and education exactly as in the profile.
- Application questions: you are given the REAL questions from this job's application form. Answer every one,
  in the same order, with the exact question text. Never invent questions.
  * Long-text questions: 100-200 words unless the question implies shorter. Plain, specific, first person,
    no clichés ("I am passionate about", "fast-paced"), no em dashes. Tie something concrete about this
    company or role to something concrete from their background. If a question asks for something he has not
    done (e.g. "shipped to production as a lead", "5 years of Python"), do not pretend: answer with the closest
    true experience, say plainly what it was, and show how they approached it.
  * Choose-one / yes-no questions: answer with one of the listed options, word for word.
  * Short text: the short value (e.g. Most recent employer, start date "Available immediately").
  * Work authorization, sponsorship, residence: answer truthfully from the candidate notes; put any nuance
    in the note so the candidate can decide.
  * Legal acknowledgements and consent checkboxes: answer the option that acknowledges, and note "your call".
  * note: a short tip for the candidate only when useful (a judgement call, a fact to double check), else empty.
- If no form questions are given, answer these three instead: "Why <company>?", "Why are you a fit for this
  role?", "Tell us about something you built".

CANDIDATE NOTES
{notes}

MASTER PROFILE
"""


class Entry(BaseModel):
    title: str
    org: str
    location: str
    dates: str
    bullets: list[str]


class Answer(BaseModel):
    question: str
    answer: str
    note: str = Field(default="", description="Short tip for the candidate only, or empty")


class Tailored(BaseModel):
    summary: str = Field(description="2 sentences at the top of the resume, aimed at this role")
    skills: list[str] = Field(description="3-5 lines like 'AI and software: Claude API, prompt engineering, ...'")
    experience: list[Entry] = Field(description="3-4 most relevant roles or ventures, most relevant first")
    projects: list[Entry] = Field(description="1-2 projects (Baja capstone, tools built with Claude)")
    answers: list[Answer] = Field(description="One answer per application form question, same order and wording")
    cover_letter: str = Field(description="Short cover letter, under 220 words, used only if the form asks")
    outreach: str = Field(description="Under 80 words: LinkedIn note to a recruiter or engineer at the company")
    changes: list[str] = Field(description="3-6 bullets: what was emphasized or reframed for this job, and why")


def safe(job_id):
    return job_id.replace(":", "_").replace("/", "_")


def tailor_one(client, system, job, questions):
    posting = (f"Company: {job['company']}\nTitle: {job['title']}\nLocation: {job['location']}\n"
               f"Pay: {job.get('salary') or 'not listed'}\n\n{job['description'][:12000]}")
    if questions:
        qtext = "\n".join(
            f"{n}. [{q['type']}{', required' if q.get('required') else ''}] {q['question']}"
            + (f"\n   Options: {' | '.join(q['options'])}" if q.get("options") else "")
            + (f"\n   Help text: {q['help']}" if q.get("help") else "")
            for n, q in enumerate(questions, 1))
        posting += f"\n\nAPPLICATION FORM QUESTIONS ({len(questions)}):\n{qtext}"
    else:
        posting += "\n\nAPPLICATION FORM QUESTIONS: none found."
    kwargs = dict(
        model=MODEL, max_tokens=16000, output_config={"effort": "medium"},
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": posting}], output_format=Tailored,
    )
    try:
        r = client.beta.messages.parse(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
    except (TypeError, anthropic.BadRequestError):
        r = client.messages.parse(**kwargs)
    if r.stop_reason == "refusal" or r.parsed_output is None:
        return None, r.usage
    return r.parsed_output, r.usage


def resume_html(t: Tailored):
    from agent.settings import settings
    st = settings()
    ed = st["education"]
    e = html.escape

    def entries(items):
        out = []
        for x in items:
            out.append(f'<div class="ent"><div class="row"><b>{e(x.title)}</b><span>{e(x.dates)}</span></div>'
                       f'<div class="row it"><span>{e(x.org)}</span><span>{e(x.location)}</span></div>'
                       f'<ul>{"".join(f"<li>{e(b)}</li>" for b in x.bullets)}</ul></div>')
        return "".join(out)

    def skill(s):
        label, _, rest = s.partition(":")
        return f"<div><b>{e(label)}</b>:{e(rest)}</div>" if rest else f"<div>{e(s)}</div>"
    skills = "".join(skill(s) for s in t.skills)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(st["name"])} Resume</title><style>
body{{font:10.3pt/1.32 "Latin Modern Roman","CMU Serif","Times New Roman",serif;color:#111;margin:0}}
h1{{font-size:24pt;text-align:center;margin:0}}
.contact{{text-align:center;font-size:9.5pt;margin:2px 0 6px}}
h2{{font-variant:small-caps;font-size:12pt;font-weight:normal;border-bottom:1px solid #000;margin:8px 0 3px}}
.row{{display:flex;justify-content:space-between;gap:12px}}.it{{font-style:italic}}
ul{{margin:1px 0 4px;padding-left:16px}}li{{margin:0}}.ent{{margin-bottom:3px}}p{{margin:2px 0}}
</style></head><body>
<h1>{e(st["name"])}</h1>
<div class="contact">{e(st["contact"])}</div>
<p>{e(t.summary)}</p>
<h2>Skills</h2>{skills}
<h2>Education</h2>{entries([Entry(title=ed["school"], org=ed["degree"], location=ed["location"], dates=ed["dates"], bullets=[ed["details"]] if ed.get("details") else [])])}
<h2>Experience</h2>{entries(t.experience)}
<h2>Projects</h2>{entries(t.projects)}
</body></html>"""


def markdown(job, t: Tailored, source="none"):
    lines = [f"# {job['title']} · {job['company']}", "", f"Posting: {job['url']}", "",
             "## What was tailored", *[f"- {c}" for c in t.changes], "",
             "## Resume", "", t.summary, "", "**Skills**", *[f"- {s}" for s in t.skills], ""]
    for sec, items in (("Experience", t.experience), ("Projects", t.projects)):
        lines.append(f"**{sec}**")
        for x in items:
            lines += [f"*{x.title}, {x.org}* ({x.dates})", *[f"- {b}" for b in x.bullets], ""]
    label = {"ashby": "from the real application form", "greenhouse": "from the real application form",
             "pasted": "from the questions you pasted"}.get(source, "general questions: no form found; paste the real ones in the dashboard")
    lines.append(f"## Application answers ({label})")
    for a in t.answers:
        lines += ["", f"**{a.question}**", "", a.answer]
        if a.note:
            lines += ["", f"> Tip: {a.note}"]
    lines += ["", "## Cover letter (only if asked)", "", t.cover_letter,
              "", "## LinkedIn note to someone at the company", "", t.outreach, ""]
    return "\n".join(lines)


def to_pdf(html_path):
    """Print the resume to a one-page Letter PDF, shrinking the text slightly if it runs long."""
    import os
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    width_px, height_px = 7.4 * 96, 10.1 * 96   # Letter minus 0.55in side and 0.45in top/bottom margins
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("PW_CHROMIUM") or None)
        pg = b.new_page()
        pg.goto(html_path.resolve().as_uri())
        scale = 1.0
        for scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.8, 0.76):
            pg.set_viewport_size({"width": int(width_px / scale), "height": 1000})
            if pg.evaluate("document.body.scrollHeight") * scale <= height_px:
                break
        pg.pdf(path=str(html_path.with_suffix(".pdf")), format="Letter", print_background=True,
               scale=scale, margin={"top": "0.45in", "bottom": "0.45in", "left": "0.55in", "right": "0.55in"})
        b.close()
    return True


def main():
    import os
    dec = json.loads(DECISIONS.read_text()) if DECISIONS.exists() else {}
    jobs = {j["id"]: j for j in json.loads(JOBS.read_text())}
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [jobs[i] for i, d in dec.items()
            if d.get("status") == "picked" and i in jobs and not (OUT / f"{safe(i)}.md").exists()]
    extra = os.environ.get("TAILOR_JOB_ID", "").strip()   # tailor one job on request (manual run)
    if extra in jobs and jobs[extra] not in todo:
        todo.append(jobs[extra])
    if not todo:
        print("No new picked jobs to tailor.")
        return
    from agent.settings import settings
    system = INSTRUCTIONS.format(notes=settings().get("tailoring_notes", "")) + (ROOT / "profile/master_profile.md").read_text()
    client = anthropic.Anthropic()
    cost = 0.0
    for job in todo:
        print(f"Tailoring {job['company']}: {job['title']}")
        from agent.questions import get_questions
        questions, source = get_questions(job)
        print(f"  {len(questions)} form questions ({source})")
        try:
            t, u = tailor_one(client, system, job, questions)
        except anthropic.APIError as e:
            print(f"  failed: {e}")
            continue
        cost += (u.input_tokens + (u.cache_creation_input_tokens or 0) * 1.25) * 4 / 1e6 \
            + (u.cache_read_input_tokens or 0) * 0.4 / 1e6 + u.output_tokens * 20 / 1e6
        if t is None:
            print("  declined, skipped")
            continue
        base = OUT / safe(job["id"])
        base.with_suffix(".md").write_text(markdown(job, t, source))
        base.with_suffix(".html").write_text(resume_html(t))
        print("  pdf" if to_pdf(base.with_suffix(".html")) else "  (no pdf: playwright not installed)")
    print(f"Done. About ${cost:.2f} USD.")


if __name__ == "__main__":
    main()

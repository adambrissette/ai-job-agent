"""Turn a tailored application (written by Claude, as JSON) into files:
data/tailored/<job>.md (resume text, answers, cover letter, outreach; shown on the dashboard),
data/tailored/<job>.html (the resume) and data/tailored/<job>.pdf (one page, ready to upload).
"""
import html
import os
import shutil
import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from agent.settings import HOME

OUT = HOME / "data/tailored"


def safe(job_id):
    return job_id.replace(":", "_").replace("/", "_")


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
@page{{size:letter;margin:0.45in 0.55in}}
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


def _browser():
    """A Chromium-based browser that can print to PDF (Edge ships with Windows)."""
    cands = [os.environ.get("JOB_AGENT_BROWSER", ""),
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
             "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    cands += [shutil.which(n) or "" for n in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome")]
    return next((c for c in cands if c and Path(c).exists()), None)


def to_pdf(html_path: Path):
    """Print the resume to a one-page Letter PDF. Returns the PDF path, or None if no browser was found."""
    pdf = html_path.with_suffix(".pdf")
    try:                                   # Playwright, if installed: can shrink long resumes onto one page
        from playwright.sync_api import sync_playwright
        width_px, height_px = 7.4 * 96, 10.1 * 96
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=_browser())
            pg = b.new_page()
            pg.goto(html_path.resolve().as_uri())
            scale = 1.0
            for scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.8, 0.76):
                pg.set_viewport_size({"width": int(width_px / scale), "height": 1000})
                if pg.evaluate("document.body.scrollHeight") * scale <= height_px:
                    break
            pg.pdf(path=str(pdf), format="Letter", print_background=True, scale=scale)
            b.close()
        return pdf
    except Exception:
        pass
    exe = _browser()                       # otherwise the browser's own headless print
    if not exe:
        return None
    import tempfile
    with tempfile.TemporaryDirectory() as profile:   # a throwaway profile, so an open browser window doesn't interfere
        args = [exe, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                "--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={pdf}", html_path.resolve().as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            args.insert(1, "--no-sandbox")            # browsers refuse to run as root without this
        try:
            subprocess.run(args, capture_output=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            return None
    return pdf if pdf.exists() else None

"""AI screening with Claude Haiku: score each new job against the master profile and
write a plain-English summary for the review dashboard.

    python -m agent.screen               # screen every job not screened yet
    python -m agent.screen --limit 20    # try a few first
Reads and updates data/jobs.json. Needs ANTHROPIC_API_KEY.
"""
import argparse
import concurrent.futures as cf
import json
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "data/jobs.json"
MODEL = "claude-haiku-5-5"

INSTRUCTIONS = """You screen job postings for one candidate, described in the profile and notes below.
For each posting, judge how good a fit it is and explain it so the candidate can decide in under a minute
whether to apply.

How to score fit (0-100):
- 80+: entry-level or new-grad friendly, matches what they are looking for, and they meet most must-haves.
- 60-79: good match with one or two gaps.
- 40-59: stretch: the right kind of role but asks for more experience or skills than they have.
- under 40: wrong field, far too senior, or blocked (citizenship, clearance, location they cannot work in).
Verdict: "apply" for 60+, "maybe" for stretches in the right kind of role, "skip" for the rest.
Be honest about gaps. Write for the candidate, in plain words, second person ("you would...").

CANDIDATE NOTES
{notes}

CANDIDATE PROFILE
"""


class Screen(BaseModel):
    fit: int = Field(description="0-100 fit score")
    track: Literal["forward_deployed", "applications_deployment", "neither"]
    verdict: Literal["apply", "maybe", "skip"]
    level: str = Field(description="e.g. 'New grad', 'Entry (0-2 yrs)', 'Mid (3-5 yrs)'")
    work_setup: str = Field(description="Remote / Hybrid / On-site, plus city; note TN visa if US on-site or hybrid")
    pay: str = Field(description="Pay range if stated, else 'Not listed'")
    summary: str = Field(description="2-3 sentences: what the company does and what you'd actually do day to day")
    why_fit: list[str] = Field(description="2-4 short bullets: what from the profile matches")
    gaps: list[str] = Field(description="0-3 short bullets: requirements you don't meet")


def screen_one(client, system, job):
    posting = (f"Company: {job['company']}\nTitle: {job['title']}\nLocation: {job['location']}\n"
               f"Workplace: {job['workplace']}\nPay: {job['salary'] or 'not in header'}\nPosted: {job['posted']}\n\n"
               f"{job['description'][:7000]}")
    r = client.messages.parse(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "low"},
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": posting}],
        output_format=Screen,
    )
    if r.stop_reason == "refusal" or r.parsed_output is None:
        return None, r.usage
    return r.parsed_output.model_dump(), r.usage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    jobs = json.loads(JOBS.read_text())
    todo = [j for j in jobs if "screen" not in j]
    if args.limit:
        todo = todo[: args.limit]
    if not todo:
        print("Nothing new to screen.")
        return

    from agent.settings import settings
    system = INSTRUCTIONS.format(notes=settings().get("screening_notes", "")) + (ROOT / "profile/master_profile.md").read_text()
    client = anthropic.Anthropic()
    tin = tout = tcache = 0
    with cf.ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(screen_one, client, system, j): j for j in todo}
        for i, f in enumerate(cf.as_completed(futs), 1):
            job = futs[f]
            try:
                res, u = f.result()
            except anthropic.APIError as e:
                print(f"  error on {job['company']} {job['title']}: {e}")
                continue
            tin += u.input_tokens + (u.cache_creation_input_tokens or 0)
            tcache += u.cache_read_input_tokens or 0
            tout += u.output_tokens
            if res:
                job["screen"] = res
            if i % 25 == 0:
                print(f"  screened {i}/{len(todo)}")
                JOBS.write_text(json.dumps(jobs, indent=1, ensure_ascii=False))

    JOBS.write_text(json.dumps(jobs, indent=1, ensure_ascii=False))
    # Haiku 5.5: $0.10 / M input, $0.50 / M output; cache reads at a fraction of input
    cost = tin * 0.10 / 1e6 + tcache * 0.01 / 1e6 + tout * 0.50 / 1e6
    done = [j for j in todo if "screen" in j]
    from datetime import date
    from agent.scan import log_run
    log_run(date.today().isoformat(), {"cost_usd": cost, "screened": [
        {"id": j["id"], "company": j["company"], "title": j["title"], "area": j.get("area", ""), "url": j.get("url"),
         "fit": j["screen"]["fit"], "verdict": j["screen"]["verdict"]} for j in done]})
    print(f"Screened {len(done)} jobs. Tokens in {tin:,} (+{tcache:,} cached), out {tout:,}. About ${cost:.3f} USD.")
    good = sorted((j for j in done if j["screen"]["verdict"] != "skip"), key=lambda j: -j["screen"]["fit"])
    for j in good[:15]:
        print(f"  {j['screen']['fit']:3}  {j['company']}: {j['title']}  [{j['screen']['work_setup']}]")


if __name__ == "__main__":
    main()

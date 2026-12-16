"""Set up your job search from what you're looking for and your experience.

    python -m agent.setup_search

Reads `looking_for` in profile/settings.yaml and profile/master_profile.md, asks Claude to
  1. write the free filter (config/search.yaml): role titles to keep and drop, seniority,
     locations, citizenship rules and pay floor, and
  2. pick 100-150 companies that hire for those roles (config/candidates.yaml),
then checks which of those companies publish their jobs on Ashby, Greenhouse or Lever
(config/companies.yaml). Run it again any time your goals change. Needs ANTHROPIC_API_KEY.
"""
import argparse
from pathlib import Path

import anthropic
import yaml
from pydantic import BaseModel, Field

from agent.settings import settings

ROOT = Path(__file__).resolve().parent.parent
MODEL = "claude-opus-5-5"

INSTRUCTIONS = """You set up an automated job search for one person. They describe what they want and you have
their full background. You write the configuration for a program that:
  - every morning downloads every posting from a list of companies' public job boards (Ashby, Greenhouse, Lever),
  - keeps a posting only if its TITLE contains one of `title_include` and none of `title_exclude`
    (case-insensitive substring match), it is not only in `location_exclude` places, its description contains
    none of `description_exclude`, it asks for at most `max_years_required` years, and its pay (when listed)
    is not below the floor,
  - then an AI scores each remaining posting against the person's profile.

Write it so the filter is generous enough to catch every role they would plausibly want, including stretch
roles, but drops obvious mismatches. The AI scoring after it handles the nuance.

title_include: 20-50 lowercase title fragments for the kinds of roles they want, including common variants
  and synonyms used by different companies (e.g. "solutions engineer", "solution engineer", "sales engineer").
  Include level words that signal entry roles if they are early career ("new grad", "associate", "junior").
title_exclude: lowercase fragments for seniority above their level and for roles they don't want
  (for an early-career person: "senior", "sr.", "staff", "principal", "lead", "manager", "director",
  "head of", "vp", "intern" unless they want internships). Use leading/trailing spaces where a short word
  could match inside another word (e.g. " iii").
location_exclude: lowercase place names (countries, regions, big cities) where they cannot or will not work.
  The program keeps a job if ANY of its listed locations is not excluded, so list every relevant region
  outside where they can work.
description_exclude: lowercase phrases that make a job impossible for them, such as citizenship or security
  clearance requirements when they lack them. Empty if none apply.
max_years_required: the largest "N+ years" requirement still worth showing them (allow stretch).
min_salary: their pay floor in each currency (0 if they gave none).
companies: 100-150 real companies that hire for these roles in the places they can work, matched to the
  industries and kinds of companies they want. Mix well-known names with fast-growing startups. For each,
  give 1-3 likely job-board slugs (the name used in URLs like jobs.ashbyhq.com/<slug>,
  boards.greenhouse.io/<slug>, jobs.lever.co/<slug>), lowercase, e.g. "scaleai", "andurilindustries".
  Group them into 3-6 short group names that describe their niche.
big_companies: up to 15 large employers they would want that run their own career sites (e.g. Amazon,
  Google, Microsoft, Salesforce), with the careers page URL. These are listed for a manual check.
summary: 3-5 sentences, written to them, explaining the search you set up.
"""


class Company(BaseModel):
    name: str
    group: str
    slugs: list[str]


class BigCompany(BaseModel):
    name: str
    careers_url: str


class Plan(BaseModel):
    title_include: list[str]
    title_exclude: list[str]
    location_exclude: list[str]
    description_exclude: list[str]
    max_years_required: int
    min_salary_usd: int
    min_salary_cad: int
    min_salary_other: int = Field(default=0, description="Floor in their local currency if not USD/CAD, else 0")
    companies: list[Company]
    big_companies: list[BigCompany]
    summary: str


def plan_search():
    st = settings()
    looking_for = (st.get("looking_for") or "").strip()
    if not looking_for:
        raise SystemExit("Fill in `looking_for` in profile/settings.yaml first: what jobs you want, where, and pay.")
    profile = (ROOT / "profile/master_profile.md").read_text()
    ask = (f"WHAT THEY ARE LOOKING FOR\n{looking_for}\n\nWHERE THEY LIVE\n{yaml.safe_dump(st.get('location', {}))}\n"
           f"NOTES\n{st.get('screening_notes', '')}\n\nTHEIR BACKGROUND\n{profile}")
    client = anthropic.Anthropic()
    kwargs = dict(model=MODEL, max_tokens=16000, output_config={"effort": "medium"},
                  system=INSTRUCTIONS, messages=[{"role": "user", "content": ask}], output_format=Plan)
    try:
        r = client.beta.messages.parse(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
    except (TypeError, anthropic.BadRequestError):
        r = client.messages.parse(**kwargs)
    if r.stop_reason == "refusal" or r.parsed_output is None:
        raise SystemExit(f"Claude could not plan the search (stop reason: {r.stop_reason}). Try again.")
    u = r.usage
    cost = (u.input_tokens * 4 + u.output_tokens * 20) / 1e6
    return r.parsed_output, cost


def write_configs(p: Plan, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    search = {
        "title_include": sorted({t.lower() for t in p.title_include}),
        "title_exclude": sorted({t.lower() for t in p.title_exclude}),
        "location_exclude": sorted({t.lower() for t in p.location_exclude}),
        "description_exclude": sorted({t.lower() for t in p.description_exclude}),
        "max_years_required": p.max_years_required,
        "min_salary_cad": p.min_salary_cad,
        "min_salary_usd": p.min_salary_usd,
    }
    (out / "search.yaml").write_text(
        "# Written by agent/setup_search.py from your goals and profile. Edit freely; re-running overwrites it.\n"
        + yaml.safe_dump(search, sort_keys=False, allow_unicode=True))
    custom = []
    for b in p.big_companies:
        entry = {"name": b.name, "group": "big_companies", "careers": b.careers_url}
        if b.name.strip().lower() == "amazon":
            entry["source"] = "amazon"   # Amazon has a public search API, so it's scanned automatically
        custom.append(entry)
    cands = {"companies": [{"name": c.name, "group": c.group, "slugs": c.slugs} for c in p.companies], "custom": custom}
    (out / "candidates.yaml").write_text(
        "# Companies to watch, chosen by agent/setup_search.py. Add or remove lines, then run\n"
        "# python -m agent.detect_boards to refresh config/companies.yaml.\n"
        + yaml.safe_dump(cands, sort_keys=False, allow_unicode=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan-only", action="store_true", help="write the plan but skip checking job boards")
    args = ap.parse_args()
    print("Asking Claude to plan your search (about 1-2 minutes)…")
    plan, cost = plan_search()
    write_configs(plan, ROOT / "config")
    print(f"\n{plan.summary}\n")
    print(f"Filter: {len(plan.title_include)} role titles, {len(plan.companies)} companies suggested "
          f"(+{len(plan.big_companies)} big companies to check by hand). About ${cost:.2f} USD.")
    if not args.plan_only:
        print("\nChecking which companies publish jobs on Ashby, Greenhouse or Lever…")
        from agent import detect_boards
        detect_boards.main()


if __name__ == "__main__":
    main()

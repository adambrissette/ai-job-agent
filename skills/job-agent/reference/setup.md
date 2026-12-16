# Setup guide (for Claude)

## Python

- Check `python3 --version` (or `python --version` on Windows). Need 3.10 or newer.
- Not installed:
  - Windows: `winget install -e --id Python.Python.3.12` (or python.org/downloads; tick "Add python.exe to PATH").
    Then open a new terminal.
  - Mac: install from python.org/downloads, or `brew install python` if they use Homebrew.
- Install packages from the skill folder: `python3 -m pip install -r requirements.txt`
  (if pip refuses with "externally managed environment", add `--user`, or use a virtual environment).
- PDFs: `agent.render` prints resumes with Microsoft Edge or Google Chrome, which most computers already have.
  `python3 -m agent.setup check` says whether one was found. If none, resumes are saved as HTML that the user can
  open and print to PDF; optionally `python3 -m pip install playwright && python3 -m playwright install chromium`.

## settings.yaml

After `python3 -m agent.setup init`, edit `~/job-agent/profile/settings.yaml`. Replace every example value
(the example person is Jordan Lee; the scripts refuse to run until `name` is changed).

- `looking_for`: their goals in their own words: roles, industries, kinds of companies, level, where, pay.
- `name`, `contact`: shown at the top of tailored resumes. `contact` is one line:
  `phone | email | linkedin | City, Region (open to relocation)`. Leave out anything they don't want shown.
- `education`: school, location, degree, dates, details (GPA, honours).
- `location`: `near_label` (e.g. "Austin area (<1 hr)"), `near_keywords` (lowercase towns within about an hour,
  plus state/province abbreviations like ", tx" where useful), `hub_city` (a big city they'd happily work in),
  `home_country` and `home_country_keywords` (lowercase country, provinces/states and big cities).
- `screening_notes`: what to favour or avoid, how bold to be with stretch roles, pay floor, work authorization.
- `tailoring_notes`: work authorization facts for application questions, and the story they want to tell.

## master_profile.md

Edit `~/job-agent/profile/master_profile.md`. Keep the headings; replace all content. Include every true
detail: each job with bullet points (what they did, tools, numbers), projects, side businesses, volunteering,
certifications, languages, interests relevant to target industries. Copy facts and numbers exactly as the user
gives them. After drafting from the resume, ask about: projects outside work, tools used, measurable results,
leadership, customer-facing work, anything they built, and interests related to the companies they want.

## config/search.yaml (the free filter)

The scanner keeps a posting only if:
- its **title** contains one of `title_include` and none of `title_exclude` (lowercase substring match);
- at least one of its locations is not in `location_exclude`;
- its description contains none of `description_exclude`;
- the smallest "N+ years" it asks for is at most `max_years_required`;
- its listed pay (if any) is not below `min_salary_usd` / `min_salary_cad`.

Make it generous enough to catch every role they'd plausibly want, including stretch roles; your scoring
handles the nuance.

```yaml
title_include:      # 20-50 lowercase title fragments for the roles they want, with variants and synonyms
  - solutions engineer
  - solution engineer
  - implementation
title_exclude:      # seniority above their level and roles they don't want
  - senior
  - "sr."
  - staff
  - principal
  - lead
  - manager
  - director
  - head of
  - " iii"
location_exclude:   # lowercase places they can't or won't work (countries, regions, big cities)
  - london
  - india
description_exclude: # phrases that make a job impossible, e.g. citizenship/clearance they lack; [] if none
  - security clearance
  - must be a u.s. citizen
max_years_required: 4
min_salary_usd: 75000
min_salary_cad: 0
```

Tips: for early-career users include "new grad", "associate", "junior", "early career" in `title_include` and
keep "intern" in `title_exclude` unless they want internships. Use leading or trailing spaces for short
fragments that could match inside other words (" iii", "vp "). A job is kept if ANY of its locations isn't
excluded, so list every region outside where they can work.

## config/candidates.yaml (companies to watch)

Pick 100-150 real companies that hire for their target roles in places they can work, matched to the industries
and kinds of companies they want: a mix of well-known names and fast-growing startups. For each, give 1-3
likely job-board slugs (the name in URLs like jobs.ashbyhq.com/<slug>, boards.greenhouse.io/<slug>,
jobs.lever.co/<slug>), lowercase. Group them into 3-6 short niche names.

```yaml
companies:
  - {name: Stripe, group: fintech}
  - {name: Scale AI, group: ai, slugs: [scaleai, scale]}
  - {name: Anduril, group: defense_tech, slugs: [andurilindustries, anduril]}
custom:             # big employers with their own career sites, listed for a manual check
  - {name: Amazon, group: big_companies, careers: "https://www.amazon.jobs", source: amazon}
  - {name: Google, group: big_companies, careers: "https://www.google.com/about/careers/applications/jobs/results/"}
```

Only Amazon has `source: amazon` (scanned automatically using their `title_include`); other `custom` entries
are listed for the user to check by hand.

Then run `python3 -m agent.detect_boards`. It tries each slug on Ashby, Greenhouse and Lever and writes
`config/companies.yaml`. Tell the user how many were found. For important companies that weren't found, try
other slug guesses (add them to `slugs`) and run it again, or leave them in the check-by-hand list.

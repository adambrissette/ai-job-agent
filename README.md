# AI Job Agent

An AI agent that job hunts while you sleep. Every morning it scans 100+ company job boards, filters out
roles that don't fit you, scores every posting against your background with Claude, and, for the jobs you
pick, writes a tailored one-page resume and answers to that job's **real** application questions.

You stay in control: nothing is ever submitted for you. You review everything in a simple dashboard,
then apply yourself.

Built by [@adambrissette](https://github.com/adambrissette), a mechanical engineering grad, with Claude.

## What it does

| Step | What happens | Where it runs | Cost |
|---|---|---|---|
| **Set up** (once) | You describe the jobs you want. Claude reads that plus your background and picks 100-150 companies that hire for those roles, plus the role titles, seniority, locations and pay floor to filter on | GitHub | ~25¢ once |
| **Scan** | Pulls postings from 100+ company job boards (Ashby, Greenhouse, Lever, Amazon) | GitHub, every morning | Free |
| **Filter** | Drops jobs by title, seniority, location, citizenship/clearance and pay | GitHub | Free |
| **Screen** | Claude Haiku scores each new match 0-100 and explains why you fit and what you're missing | GitHub | ~2¢ a day |
| **Review** | A dashboard on your computer: pick jobs, skip jobs, track applications, see what changed each day | Your computer | Free |
| **Tailor** | Claude Opus writes a one-page resume PDF, answers to the job's real form questions, a cover letter and a LinkedIn note | GitHub, after you pick | ~10-15¢ a job |

Honesty is built in: the AI may reword and reorder your experience, but it is told never to invent a skill,
employer, title, date or number that is not in your profile. Read every resume and answer before you send it.

## What you need

- A free [GitHub](https://github.com) account
- An [Anthropic API key](https://console.anthropic.com) with a few dollars of credit (about $5-20 a month)
- Python 3.12+ and Git on your computer (for the dashboard)

## Setup

**Full step-by-step guide for beginners: [SETUP.md](SETUP.md).** Short version:

1. Click **Use this template → Create a new repository** and make it **Private**.
   Your copy will hold your resume and job history, so never make it public, and don't use "Fork".
2. In your new repo, copy `profile/settings.example.yaml` to `profile/settings.yaml` and
   `profile/master_profile.example.md` to `profile/master_profile.md`, then fill both in with your own details.
   Start with `looking_for`: describe, in your own words, the jobs you want, where, and your pay floor.
3. Add your Anthropic API key as a repository secret named `ANTHROPIC_API_KEY`
   (Settings → Secrets and variables → Actions).
4. Go to **Actions → Set up my job search → Run workflow**. Claude builds your company list and filters
   (`config/candidates.yaml`, `config/search.yaml`) from your goals and background. Review and edit them if you like.
5. Go to **Actions → Daily job scan → Run workflow**. After that it runs every morning on its own.
6. On your computer: `git clone` your repo, `pip install -r requirements.txt`, then `python -m agent.dashboard`.

## Daily use

Open the dashboard (`python -m agent.dashboard`). It syncs with GitHub on start.
- **Daily changes** shows what the morning run found and which postings were taken down.
- **To review**: click **Pick: tailor this** or **Skip**, then **Sync with GitHub**.
- A few minutes later, **Sync** again: picked jobs now have **View resume and answers** and **Resume PDF**.
- Apply on the company's site, then click **Mark applied**. Track interviews in their own tab.

## Files

| Path | What it is |
|---|---|
| `profile/settings.yaml` | Your name, contact line, education, home location, and notes for the AI |
| `profile/master_profile.md` | Everything true about you; tailoring draws only from this |
| `config/candidates.yaml` | Companies to watch, chosen for you by the setup step (add or remove lines anytime) |
| `config/search.yaml` | The free filter, written for you by the setup step: titles, seniority, locations, pay |
| `config/company_rules.yaml` | Companies that cap applications (the dashboard warns you) |
| `data/` | Jobs, your decisions, daily change logs and tailored applications (written by the agent) |

## Good to know

- Only public job board APIs are used. It does not touch LinkedIn or Indeed and does not log in anywhere.
- Some companies cap applications (Ramp allows 2 per 60 days). Add them to `config/company_rules.yaml`.
- Postings disappear fast. Apply soon after a good one shows up.
- Moonshots are fine, but a referral beats a cold application. Each tailored job includes a LinkedIn note.

## License

MIT. Use it, change it, share it.

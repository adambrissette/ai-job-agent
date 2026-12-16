# AI Job Agent: a Claude skill

<img src=".claude-plugin/icon.png" width="96" align="right" alt="">

Your own AI job agent, running inside Claude. Tell it what jobs you want; it builds your search, scans
100+ company job boards, scores every posting against your background, and writes a tailored one-page
resume plus answers to each job's **real** application questions for the jobs you pick.

- **Two editions:** a chat edition anyone can use in normal Claude chat, and a full edition for Claude Code.
- **No API keys, no accounts to set up, no coding.** Your Claude does the thinking; small helper scripts
  do the downloading and PDF-making.
- **Nothing is ever submitted for you.** You review everything on a dashboard and apply yourself.
- **It never invents experience.** It rewords and reorders what's true about you, and asks when something is missing.

Built by [@adambrissette](https://github.com/adambrissette), a mechanical engineering grad, with Claude.

---

## Two editions

| | **Chat edition** | **Full edition (Claude Code)** |
|---|---|---|
| Works in | Normal Claude chat (claude.ai, desktop and mobile apps) | Claude Code (desktop app's Code tab, or a terminal) |
| Setup | Upload one file. No installs. | One install line; Claude sets up the rest |
| Builds your profile from your resume | ✅ | ✅ |
| **Paste a job link → tailored resume (PDF + Word) and answers to the real application questions** | ✅ | ✅ |
| Fit score and "should I apply?" | ✅ for each job you paste | ✅ for every job, automatically |
| Finding jobs | A quick web search when you ask | Scans 100+ company job boards every time you ask, and logs what's new |
| Dashboard and tracking | A tracker file in your Project | A full dashboard on your computer |
| Best for | Anyone. Start here. | People who want the whole agent |

---

## Chat edition: install (2 minutes)

1. **Download** [`job-agent-chat.zip`](https://github.com/adambrissette/ai-job-agent/raw/main/dist/job-agent-chat.zip).
   **Don't unzip it.**
2. In Claude, open **Settings** → **Plugins** → **Skills**, then click **Find and add more skills** at the bottom.
3. Click **Add** → **Upload plugin**, drag in the `job-agent-chat.zip` you downloaded, and click **Upload**.
   That's it: the skill is installed.
4. Click **Try in chat** (or start any new chat) and say **"set up my job agent"**, then drag in your resume.
   Claude interviews you about the jobs you want and builds your profile.

**Optional, so Claude remembers you in future chats:** Claude gives you two files at the end of setup,
`master_profile.md` and `job_goals.md`. Create a **Project** (sidebar → Projects → New project), add both
files to it, and do your job chats inside that Project. Without a Project, just drag the two files into a new
chat whenever you use the agent.

**Then, any time:**
- Paste a job link and say **"tailor my resume for this job"**: you get a one-page PDF and Word resume, answers
  to the application's questions, a cover letter and a LinkedIn note.
- **"Is this a good fit?"** with a link: fit score, what the job is, why you fit, your gaps.
- **"Find me jobs"**: a quick search for fresh openings that match your goals.
- **"I applied to X"**: updates your application tracker.

---

## Full edition (Claude Code): install (2 minutes)

You need **Claude Code**: it comes with a paid Claude plan (Pro or Max). Use it in the
[Claude desktop app](https://claude.ai/download) (open the **Code** tab) or in a terminal
([install guide](https://docs.claude.com/en/docs/claude-code/setup)).

**Option A: let Claude install it.** Paste this into Claude Code:

```
Install the Claude skill from https://github.com/adambrissette/ai-job-agent, then set up my job agent.
```

**Option B: plugin command.** In Claude Code, type:

```
/plugin install job-agent --marketplace adambrissette/ai-job-agent
```

(On older versions: `/plugin marketplace add adambrissette/ai-job-agent`, then `/plugin install job-agent@ai-job-agent`.)

**Option C: manual.**

```
git clone https://github.com/adambrissette/ai-job-agent.git
cp -r ai-job-agent/skills/job-agent ~/.claude/skills/
```

## Full edition: set up your job search (15 minutes)

Say **"set up my job agent"**. Claude will:

1. Check your computer has Python (and help you install it if not).
2. **Ask you what you're looking for:** roles, industries, where you can work, pay, experience level, work authorization.
3. **Read your resume** (drag the PDF into the chat) and ask follow-up questions to capture everything
   that isn't on it: projects, side businesses, tools, numbers, wins. More detail means better applications.
4. **Pick 100-150 companies** that hire for your roles, and find their job boards.
5. Run your first scan, score the results, and show you the best matches.

Everything is saved in a folder on your computer called **`job-agent`** (in your home folder).

## Full edition: every day

| Say this | What happens |
|---|---|
| **"find me jobs"** | Scans every company's job board for new postings, scores each against your profile, and shows the best new matches |
| **"open my job dashboard"** | Opens your dashboard in the browser (or double-click `start-dashboard` in your `job-agent` folder) |
| **"tailor my picked jobs"** | For each job you picked: a one-page resume PDF, answers to that job's real application questions, a short cover letter and a LinkedIn note |
| **"I also did X"** | Adds it to your profile so future resumes can use it |
| **"I want different roles now"** | Updates your goals and rebuilds your company list and filters |

**On the dashboard:**
- **Daily changes:** what each scan found and which postings were taken down.
- **To review:** new matches, best first, with what the job is, why you fit, your gaps, pay and location.
  Click **Pick: tailor this** or **Skip**.
- **Picked:** once Claude has tailored a job, **View resume and answers** and **Resume PDF** appear.
  Apply on the company's site, then click **Mark applied**.
- **Applied / Interviewing / Rejected / closed / Skipped:** track every application, newest first.

## Good to know (full edition)

- **Job sources:** the public job boards companies use for their own careers pages (Ashby, Greenhouse,
  Lever), plus Amazon's job search. It doesn't use LinkedIn or Indeed and doesn't sign in anywhere. Big
  companies with their own career sites are listed for you to check by hand.
- **Application questions:** for Ashby and Greenhouse jobs, the real form questions are fetched
  automatically. For others, paste the questions into the dashboard box or the chat.
- **Privacy:** your profile and job history stay on your computer in the `job-agent` folder. Job postings
  and your profile are read by Claude when it scores and writes, the same as anything else you share with Claude.
- **Usage:** scoring and writing use your Claude plan's usage. The first scan can turn up a few hundred
  jobs; Claude scores them in batches and tells you if it stops partway. Later days are much smaller.
- **PDFs** are made with Microsoft Edge or Google Chrome, which most computers already have.
- **Company limits:** some companies cap applications (for example, 2 per 60 days). Tell Claude when you hit
  one and the dashboard will warn you on that company's jobs.
- Good jobs disappear within days, so apply soon after a good match shows up. A message to someone at the
  company beats a cold application, which is why every tailored job includes a LinkedIn note.

## What's inside

```
skills/job-agent/          full edition (Claude Code)
  SKILL.md                 instructions Claude follows
  reference/               guides for setup, scoring and tailoring
  agent/                   helper scripts: scan, filter, job-board detection, form questions, PDFs, dashboard
  templates/               starting profile files
chat-edition/job-agent-chat/   chat edition (source of dist/job-agent-chat.zip)
  SKILL.md
  scripts/                 fetch a job link + its form questions; make the resume PDF and Word file
```

## License

MIT. Use it, change it, share it.

# AI Job Agent

An AI agent that job hunts while you sleep. You tell it what jobs you want. Every morning it checks 100+
company job boards, throws out the jobs that don't fit, and scores the rest against your background with
Claude (an AI from Anthropic). For the jobs you pick, it writes a tailored one-page resume and answers to
that job's **real** application questions.

Nothing is ever submitted for you. You review everything on a simple dashboard and apply yourself.

Built by [@adambrissette](https://github.com/adambrissette), a mechanical engineering grad, with Claude.

---

## Contents

1. [What you'll end up with](#1-what-youll-end-up-with)
2. [Make your own copy](#2-make-your-own-copy-5-minutes)
3. [Fill in your profile](#3-fill-in-your-profile-15-minutes)
4. [Get an Anthropic API key and give it to GitHub](#4-get-an-anthropic-api-key-and-give-it-to-github-5-minutes)
5. [Let the AI set up your search](#5-let-the-ai-set-up-your-search-5-minutes)
6. [Install the dashboard on your computer](#6-install-the-dashboard-on-your-computer-15-minutes)
7. [Using it every day](#7-using-it-every-day)
8. [Troubleshooting](#8-troubleshooting)
9. [Costs, privacy and FAQ](#9-costs-privacy-and-faq)

**Total time:** about 45 minutes, once. **Cost:** about $5-15 a month in AI usage. **Skills needed:** none.
You'll copy and paste a few things. Every click is written out below.

---

## 1. What you'll end up with

| What | How it works |
|---|---|
| **A personal job search** | You describe the jobs you want in plain words. The AI picks 100-150 companies that hire for those roles and sets up filters for job titles, experience level, locations and pay. |
| **A morning scan** | Every morning, GitHub (a free website that stores code and can run it on a schedule) checks all those companies' job boards for you. Your computer can be off. |
| **AI scoring** | Each new job gets a fit score out of 100, a plain-English summary of the job, why you fit, and what you're missing. |
| **A dashboard** | A web page on your computer where you pick jobs you like, skip the rest, and track what you applied to. |
| **Tailored applications** | For every job you pick: a one-page resume PDF, answers to that job's real application questions, a short cover letter, and a LinkedIn message for someone at the company. |

The AI is told to only use facts from your profile. It can reword and reorder your experience, but it must
never invent skills, jobs or numbers. Still, read everything before you send it.

---

## 2. Make your own copy (5 minutes)

1. **Make a free GitHub account** at [github.com/signup](https://github.com/signup) if you don't have one,
   and sign in.
2. Come back to this page and click the green **Use this template** button near the top right,
   then **Create a new repository**.
   (A "repository", or "repo", is just a project folder on GitHub.)
3. On the next page:
   - **Repository name:** type `job-agent`
   - **Choose visibility:** pick **Private**. This is important: your copy will hold your resume,
     contact details and job history. Private means only you can see it.
   - Click **Create repository**.

You now have your own copy at `github.com/YOUR-USERNAME/job-agent`. **Do every step below in your copy, not
on this page.**

---

## 3. Fill in your profile (15 minutes)

You'll edit two files directly on the GitHub website. To edit a file on GitHub: click the file's name,
click the **pencil icon** (Edit) at the top right of the file, make your changes, then click the green
**Commit changes...** button and **Commit changes** again in the box that pops up. That saves it.

### 3a. Your settings

1. In your repo, click the **`profile`** folder, then **`settings.yaml`**, then the **pencil icon**.
2. Replace the example person (Jordan Lee) with your own details. Go line by line:
   - **`looking_for`** is the most important part. In your own words, write what jobs you want: the kind of
     role, industries or companies you like, your experience level, where you can work (remote, cities,
     countries) and your minimum pay. Write it like you'd explain it to a friend.
   - **`name`** and **`contact`**: these go at the top of your tailored resumes.
   - **`education`**: your school, degree and dates.
   - **`location`**: where you live, so the dashboard can label which jobs are near you.
     `near_keywords` are towns within about an hour of you.
   - **`screening_notes`** and **`tailoring_notes`**: anything else the AI should know, such as your work
     authorization ("US citizen", "Canadian, would need a visa for the US"), roles to avoid, or industries
     to favour.
3. Keep the layout the same: each setting name, a colon, then your text. Keep the `|` symbols and the
   indentation (spaces at the start of lines) the way they are in the example.
4. Click **Commit changes...** → **Commit changes**.

### 3b. Your master profile

This file is everything true about you. The AI only uses what's written here, so **more is better**:
every job, internship, project, side business, volunteer role, tool, skill and number you can think of.

1. In the **`profile`** folder, click **`master_profile.md`**, then the **pencil icon**.
2. Delete the example text and write your own, using the same headings.

**Shortcut: let an AI write it from your resume.** Open [claude.ai](https://claude.ai) or ChatGPT, upload
your resume, and paste this:

> Turn my resume into a "master profile" in Markdown with these headings: Contact and work authorization,
> Targets, Education, Skills, Work experience (one ### heading per job with bullet points), Projects,
> What I want in a role. Keep every fact and number exactly as written and don't add anything that isn't
> in my resume. Then ask me 10 questions about experience, projects, tools or results that are missing,
> and add my answers.

Paste the result into `master_profile.md` and click **Commit changes...** → **Commit changes**.

---

## 4. Get an Anthropic API key and give it to GitHub (5 minutes)

An **API key** is a password that lets the agent use Claude. You pay for what it uses: usually a few
cents a day. This is separate from any Claude.ai subscription.

**Get the key:**
1. Go to [console.anthropic.com](https://console.anthropic.com) and sign up (you can use Google sign-in).
2. Click **Billing** and add credit. $10 lasts most people several weeks.
3. Optional but smart: under **Settings → Limits**, set a monthly spend limit, for example $20.
4. Go back to the main page and click **Get API key → Create key**. Name it `job-agent` and click **Create**.
5. **Copy the key now.** It's only shown once. Don't paste it anywhere except step 9 below: not in a file,
   not in a chat, not in an email.

**Give it to GitHub:**

6. In your `job-agent` repo on GitHub, click **Settings** (the gear tab at the top of the repo).
7. In the left menu, click **Secrets and variables**, then **Actions**.
8. Click the green **New repository secret** button.
9. **Name:** type `ANTHROPIC_API_KEY` exactly like that. **Secret:** paste your key. Click **Add secret**.

GitHub stores it encrypted. Nobody, including you, can view it again; the agent can only use it.

---

## 5. Let the AI set up your search (5 minutes)

1. In your repo, click the **Actions** tab at the top.
2. If you see a message about workflows, click **I understand my workflows, go ahead and enable them**.
3. In the left list, click **Set up my job search**, then the **Run workflow** button on the right, then the
   green **Run workflow** button in the box that opens. (Leave the checkbox unticked.)
4. After a few seconds, a run appears. Click it to watch. It takes about 3 minutes.
   - 🟡 spinning = still working, ✅ green check = done, ❌ red X = something went wrong
     (see [Troubleshooting](#8-troubleshooting)).
5. When it's done, click the run, then **setup**, then the step **Plan the search with Claude** to read a
   summary of the search it built for you.
6. Now click **Daily job scan** in the left list → **Run workflow** → **Run workflow**. This is the first
   scan. It takes about 5 minutes. From now on it runs on its own every morning at about 5 AM Eastern.

Want to see or change what it chose? In your repo, open the **`config`** folder:
`candidates.yaml` lists the companies and `search.yaml` lists the job titles, locations and pay floor.
You can edit them like the profile files. If your goals change, update `looking_for` and run
**Set up my job search** again.

---

## 6. Install the dashboard on your computer (15 minutes)

The dashboard runs on your own computer. You need two free programs: **Python** (runs the dashboard)
and **Git** (downloads your repo and keeps it in sync with GitHub).

### Windows

1. **Install Python:** go to [python.org/downloads](https://www.python.org/downloads/) and click the big
   **Download Python** button. Open the file. If you see a checkbox that says **Add python.exe to PATH**,
   tick it. Click **Install**, and type `y` and Enter for any questions in the black window.
2. **Install Git:** go to [git-scm.com/downloads/win](https://git-scm.com/downloads/win), download it,
   open it, and click **Next** on every screen (the defaults are fine), then **Install**.
3. **Open PowerShell:** click the Start menu, type `PowerShell`, and open **Windows PowerShell**.
   It's a window where you type commands.
4. **Paste these lines one at a time.** Copy a line, right-click in PowerShell (or press Ctrl+V) to paste,
   press **Enter**, and wait for it to finish before the next one. Replace the parts in CAPITALS with your
   own name, email and GitHub username.
   ```
   git config --global user.name "YOUR NAME"
   git config --global user.email "YOUR EMAIL"
   git config --global credential.gitHubAuthModes device
   cd ~\Documents
   git clone https://github.com/YOUR-USERNAME/job-agent.git
   ```
5. The last line asks you to sign in to GitHub. It shows a short **code** and the address
   **github.com/login/device**. Open that address in your browser, type the code, and click **Authorize**.
   Back in PowerShell, wait until you see `Resolving deltas: 100%, done`.
6. **Open the dashboard:** open File Explorer → **Documents** → **job-agent** and double-click
   **`start-dashboard.bat`**. The first time it takes a minute to install what it needs, then your browser
   opens the dashboard. Keep the black window open while you use it; close it when you're done.

### Mac

1. **Install Python:** go to [python.org/downloads](https://www.python.org/downloads/), click
   **Download Python**, open the file and follow the installer.
2. **Open Terminal:** press **Cmd + Space**, type `Terminal`, and press Enter.
3. **Install Git:** paste `git --version` into Terminal and press Enter. If a box asks to install
   "command line developer tools", click **Install** and wait for it to finish.
4. **Paste these lines one at a time**, pressing Enter after each. Replace the parts in CAPITALS.
   ```
   git config --global user.name "YOUR NAME"
   git config --global user.email "YOUR EMAIL"
   cd ~/Documents
   git clone https://github.com/YOUR-USERNAME/job-agent.git
   ```
5. If Terminal asks for a **username**, type your GitHub username. For the **password**, GitHub needs a
   token instead: open [github.com/settings/tokens/new](https://github.com/settings/tokens/new), name it
   `job-agent`, tick **repo**, click **Generate token**, copy it, and paste it as the password
   (nothing shows while you paste; that's normal).
6. **Open the dashboard:** open Finder → **Documents** → **job-agent** and double-click
   **`start-dashboard.command`**. (If your Mac says it can't be opened, right-click it → **Open** → **Open**.)
   Your browser opens the dashboard. Keep the Terminal window open while you use it.

---

## 7. Using it every day

**Open the dashboard:** double-click `start-dashboard.bat` (Windows) or `start-dashboard.command` (Mac)
in your `job-agent` folder. It downloads that morning's new jobs automatically.

**The tabs:**
- **Daily changes:** what the morning scan found, what it cost, and which job postings were taken down.
- **To review:** your new matches, best fit first. The buttons at the top filter by location.
  Tick **Show jobs the AI scored low** to see everything.
- **Picked, Applied, Interviewing, Skipped:** where each job is in your search.

**Your routine:**
1. Go through **To review**. Click **Pick: tailor this** on jobs you want, **Skip** on the rest.
   Stretch jobs are worth a shot.
2. Click **Sync with GitHub**. This sends your picks to GitHub, which starts writing your tailored
   applications (about 1 minute per job).
3. Wait about 5 minutes, then click **Sync with GitHub** again. In the **Picked** tab, each job now has
   **View resume and answers** and **Resume PDF**.
4. Click **Open posting**, apply on the company's site with your PDF and the answers, then click
   **Mark applied**. When you hear back, move it to **Interviewing** or mark it closed.

**Good to know:**
- If an application form has different questions than the ones answered, open the job in **Picked**, click
  **Questions on the form don't match?**, paste the questions, save, and Sync. It re-writes the answers.
- Some companies limit how many times you can apply (for example, 2 per 60 days). The dashboard warns you.
- Good jobs disappear within days. Apply soon after they show up.
- A message to someone at the company beats a cold application. Every tailored job includes a LinkedIn note.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| **A red ❌ on the Actions tab** | Click the run, click the red step, and read the last lines. "still has the example person" → finish step 3. "authentication" or "API key" → redo step 4 (the secret name must be exactly `ANTHROPIC_API_KEY`). "credit balance" → add credit at console.anthropic.com. |
| **`python` is not recognized** (Windows) | Python isn't on PATH. Re-run the Python installer, choose **Modify** or reinstall, and tick **Add python.exe to PATH**. Then close and reopen PowerShell. |
| **The GitHub sign-in hangs** during `git clone` | Press Ctrl+C. Delete the half-made `job-agent` folder in Documents. Make sure you ran the `credential.gitHubAuthModes device` line, then run the `git clone` line again and use the code. |
| **"destination path 'job-agent' already exists"** | A previous try left a folder. Delete `Documents\job-agent` and run `git clone` again. |
| **The dashboard page won't load or buttons do nothing** | The black window must stay open. Close it and double-click the start file again. |
| **Sync shows an error** | Read the message under the search bar. "Please tell me who you are" → run the two `git config --global user...` lines from step 6. |
| **Picked jobs never get a resume** | Check the Actions tab for a **Tailor picked jobs** run. No run → your Sync didn't reach GitHub (see the line above). Red ❌ → see the first row. |
| **Too few jobs** | Make `looking_for` broader (more roles, more locations, more stretch) and run **Set up my job search** again. |
| **Too many bad jobs** | Say what you don't want in `looking_for` and `screening_notes`, and run **Set up my job search** again. |

Stuck on something else? Copy the exact error text into Claude or ChatGPT and ask what it means. That
solves most problems in a minute.

---

## 9. Costs, privacy and FAQ

**What does it cost?**
- GitHub: free.
- Setting up your search: about 25 cents each time you run it.
- Daily screening with Claude Haiku: about 2 cents a day (the first scan is about 25 cents, since it scores
  every open job).
- Tailoring with Claude Opus: about 10-15 cents for each job you pick.
- Your usage and spending are shown at console.anthropic.com.

**Is my information private?** Your copy is a private repo, so only you can see your profile, jobs and
applications. Your API key is stored encrypted by GitHub. Job descriptions and your profile are sent to
Anthropic's API to do the scoring and writing.

**Does it apply for me?** No. It finds, scores and prepares applications. You review and submit them
yourself, which keeps you in control and avoids sending something wrong.

**Which job sites does it use?** The public job boards that companies use for their own careers pages
(Ashby, Greenhouse and Lever), plus Amazon's job search. It doesn't use LinkedIn or Indeed and doesn't
sign in to anything. Big companies with their own career sites are listed for you to check by hand.

**Can I add a company?** Yes: add a line to `config/candidates.yaml`, then in your job-agent folder run
`python -m agent.detect_boards` and Sync. Or mention the company in `looking_for` and run the setup again.

**Can I share it?** It's MIT licensed: use it, change it, share it.

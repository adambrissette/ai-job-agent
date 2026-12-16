# Setup guide (no coding experience needed)

About 30 minutes, once. If a step shows an error, copy the error text into Claude or ChatGPT and ask what it means.

## 1. Make your own private copy

1. Sign in to GitHub and open this repository.
2. Click the green **Use this template** button → **Create a new repository**.
3. Name it `job-agent` and choose **Private**. This matters: your copy will contain your resume, contact
   details and job history.
4. Click **Create repository**.

## 2. Add your details

In **your** new repository on github.com:

1. Open the `profile` folder → `settings.example.yaml` → the pencil icon (Edit).
   Start with **`looking_for`**: in plain words, what jobs you want (roles, industries, kinds of companies),
   where (remote, cities, countries), your experience level and your pay floor. Then fill in your name,
   contact line, education, where you live and the notes. Then rename the file to
   `settings.yaml` (edit the name box at the top) and click **Commit changes**.
2. Do the same with `master_profile.example.md`, renamed to `master_profile.md`. Put **everything** true about
   you in here: every job, project, side business, tool and number. The AI only uses what's written here.

## 3. Get an Anthropic API key

1. Go to [console.anthropic.com](https://console.anthropic.com) and sign up.
2. Add credit (Billing). $10 lasts most people several weeks. Set a monthly spend limit under Limits.
3. Click **Get API key → Create key**, name it `job-agent`, and copy it. It is shown only once.
   Never paste it into code, a chat or a public place.

## 4. Give the key to GitHub

1. In your repository: **Settings → Secrets and variables → Actions → New repository secret**.
2. Name: `ANTHROPIC_API_KEY`. Secret: paste the key. Click **Add secret**.

## 5. Set up your search, then run it

1. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
2. Click **Set up my job search → Run workflow → Run workflow**. Claude reads what you're looking for and your
   background, picks 100-150 companies that hire for those roles, and writes your filters. Takes about 3 minutes
   and costs about 25 cents. Open the run to read its summary.
3. Optional: look at `config/candidates.yaml` (companies) and `config/search.yaml` (role titles, locations, pay)
   and add or remove anything. Run the setup again whenever your goals change.
4. Click **Daily job scan → Run workflow → Run workflow**. Wait about 5 minutes for the green check.
   From now on it runs every morning automatically.

## 6. Set up the dashboard on your computer

1. Install **Python** from [python.org](https://www.python.org/downloads/) (on Windows, say yes to adding it to PATH)
   and **Git** from [git-scm.com](https://git-scm.com/downloads).
2. Open PowerShell (Windows) or Terminal (Mac) and run, one line at a time
   (replace `YOUR-USERNAME`):
   ```
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   cd ~/Documents
   git clone https://github.com/YOUR-USERNAME/job-agent.git
   cd job-agent
   python -m pip install -r requirements.txt
   python -m agent.dashboard
   ```
   A GitHub sign-in window appears the first time you clone. If it hangs, press Ctrl+C, run
   `git config --global credential.gitHubAuthModes device`, delete the half-made `job-agent` folder and clone
   again: you'll get a short code to enter at github.com/login/device.
3. Your browser opens the dashboard at http://localhost:8765. Leave the terminal window open while you use it.

**Every day after that:** open the terminal, `cd ~/Documents/job-agent`, then `python -m agent.dashboard`.

## Changing which companies are watched

Easiest: update `looking_for` and run **Set up my job search** again. Or edit `config/candidates.yaml`
(one line per company) by hand, then on your computer run:
```
python -m agent.detect_boards
```
and click **Sync** in the dashboard. Companies that aren't on Ashby, Greenhouse or Lever are listed under
`check_by_hand` in `config/companies.yaml`.

## Costs

- Setting up your search: about 25 cents each time you run it.
- GitHub: free (the daily run takes a few minutes of the free monthly allowance).
- Screening with Claude Haiku: about 2 cents a day; the very first run screens a backlog (about 20-30 cents).
- Tailoring with Claude Opus: about 10-15 cents per job you pick.

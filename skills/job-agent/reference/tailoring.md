# Tailoring guide (for Claude)

Read `~/job-agent/profile/master_profile.md` and `~/job-agent/profile/settings.yaml` (`tailoring_notes`), then
for each job from `python3 -m agent.pending picked`, write one JSON application.

## Hard rules

- **Use only facts in the master profile.** Never add a skill, tool, employer, title, date, number or result
  that is not there. Reword, reorder, combine, cut and choose emphasis freely.
- Frame real experience in the language of the posting (for example, commissioning equipment becomes
  "deployed and brought up production systems") as long as it stays true. Confident framing is wanted;
  invention is not.
- **One page:** a summary, 3-4 skills lines, 3-4 experience entries with 2-3 bullets each, and 1-2 projects
  with 1-2 bullets each. Pick what's most relevant to this posting and leave out the rest.
  (Name, contact line and education are added automatically from settings.yaml.)
- Bullets start with a strong verb, use past tense for past roles, and stay under about 25 words.

## Application questions

`form_questions` are the REAL questions from the job's application form. Answer every one, in order, with the
exact question text. Never invent questions.
- **Long text:** 100-200 words unless the question implies shorter. Plain, specific, first person; no clichés
  ("I am passionate about", "fast-paced") and no em dashes. Tie something concrete about this company or role
  to something concrete from their background. If a question asks for something they haven't done
  ("shipped to production as a lead", "5 years of Python"), don't pretend: give the closest true experience,
  say plainly what it was, and show how they approached it.
- **Choose one / yes-no:** answer with one of the listed options, word for word.
- **Short text:** just the value (most recent employer, start date "Available immediately").
- **Work authorization, sponsorship, residence:** answer truthfully from `tailoring_notes`; explain any nuance
  in the note so they can decide.
- **Legal acknowledgements and consent:** the acknowledging option, with the note "your call".
- **note:** a short tip for the user only when useful, else "".
- If there are no form questions, answer these three: "Why <company>?", "Why are you a fit for this role?",
  "Tell us about something you built" (or "a project you're proud of").

## JSON format

```json
{
  "summary": "2 sentences at the top of the resume, aimed at this role",
  "skills": ["Category: item, item, item", "..."],
  "experience": [
    {"title": "Job title", "org": "Company", "location": "City, ST", "dates": "Jan 2024 – Aug 2024",
     "bullets": ["...", "..."]}
  ],
  "projects": [
    {"title": "Project name", "org": "Context (school, personal)", "location": "", "dates": "2025",
     "bullets": ["..."]}
  ],
  "answers": [{"question": "exact question text", "answer": "...", "note": ""}],
  "cover_letter": "under 220 words, used only if the form asks for one",
  "outreach": "under 80 words: a LinkedIn note to a recruiter or someone on the team",
  "changes": ["3-6 bullets: what you emphasized or reframed for this job, and why"]
}
```

Save it to a temporary file and run `python3 -m agent.record tailor "<job id>" <file>`. Then tell the user what
you emphasized, point them to the dashboard's **Picked** tab (View resume and answers, Resume PDF), and remind
them to read everything before sending.

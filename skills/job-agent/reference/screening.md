# Screening guide (for Claude)

Read `~/job-agent/profile/settings.yaml` (especially `looking_for` and `screening_notes`) and
`~/job-agent/profile/master_profile.md` once, then score every job from `python3 -m agent.pending screen`.

## Score (fit, 0-100)

- **80+**: entry-level or new-grad friendly (or at their level), exactly the kind of role they want, and they
  meet most must-haves.
- **60-79**: a good match with one or two gaps.
- **40-59**: a stretch: the right kind of role, but it asks for more experience or skills than they have.
- **under 40**: wrong field, far too senior, or blocked (citizenship, clearance, a location they can't work in).

Follow their `screening_notes` on how bold to be. Many people want stretch roles shown: when in doubt between
"maybe" and "skip" for a role of the right kind, choose "maybe".

## Verdict

`apply` for 60+, `maybe` for stretches of the right kind, `skip` for the rest.

## What to write for each job (JSON fields)

```json
{
  "id": "ashby:company:1234",
  "fit": 72,
  "track": "short label for the kind of role, e.g. solutions engineering",
  "verdict": "apply",
  "level": "e.g. New grad / Entry (0-2 yrs) / Mid (3-5 yrs)",
  "work_setup": "Remote / Hybrid / On-site, plus city; note visa needs from their notes",
  "pay": "the range if stated, else Not listed",
  "summary": "2-3 sentences: what the company does and what they'd actually do day to day",
  "why_fit": ["2-4 short bullets: what from their profile matches"],
  "gaps": ["0-3 short bullets: requirements they don't meet"]
}
```

Write to the user in plain words, second person ("you would…"). Be honest about gaps. Use the exact `id` from
the input. Save all results for a batch as one JSON list and run
`python3 -m agent.record screen <file>`.

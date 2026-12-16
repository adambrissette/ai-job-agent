"""Get the real application questions for a job.

Ashby and Greenhouse publish each job's application form. For other sites (Lever, Amazon, Workday...),
paste the questions into the dashboard and they are saved to data/questions/<job>.json.
"""
import json
import re
from pathlib import Path

from agent.sources import get_json, strip_html

ROOT = Path(__file__).resolve().parent.parent
MANUAL = ROOT / "data/questions"

# Fields the form fills from your profile; no answer needs writing for these.
BASIC = re.compile(r"^\s*(first name|last name|full name|name|preferred (first |last )?name|e-?mail|phone( number)?|"
                   r"resume|resume/cv|cv|cover letter|linkedin( profile| url)?|github|website|portfolio|"
                   r"location|city|address|current location)\s*\??\s*$", re.I)

ASHBY_QUERY = """query ApiJobPosting($organizationHostedJobsPageName: String!, $jobPostingId: String!) {
  jobPosting(organizationHostedJobsPageName: $organizationHostedJobsPageName, jobPostingId: $jobPostingId) {
    applicationForm { sections { fieldEntries { ... on FormFieldEntry { isRequired descriptionHtml field } } } } } }"""

TYPES = {"LongText": "long text", "String": "short text", "ValueSelect": "choose one", "MultiValueSelect": "choose any",
         "Boolean": "yes/no", "Number": "number", "Date": "date", "Email": "short text", "Phone": "short text",
         "textarea": "long text", "input_text": "short text", "multi_value_single_select": "choose one",
         "multi_value_multi_select": "choose any", "input_file": "file"}


def ashby(slug, job_id):
    d = get_json("https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobPosting",
                 data={"operationName": "ApiJobPosting", "query": ASHBY_QUERY,
                       "variables": {"organizationHostedJobsPageName": slug, "jobPostingId": job_id}})
    out = []
    for sec in d["data"]["jobPosting"]["applicationForm"]["sections"]:
        for f in sec.get("fieldEntries") or []:
            fl = f.get("field") or {}
            kind = TYPES.get(fl.get("type"), fl.get("type", "").lower())
            if kind == "file":
                continue
            opts = [o.get("label", "").strip() for o in fl.get("selectableValues") or []]
            out.append({"question": (fl.get("title") or "").strip(), "type": kind, "required": f.get("isRequired", False),
                        "options": opts, "help": strip_html(f.get("descriptionHtml") or "")[:300]})
    return out


def greenhouse(slug, job_id):
    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{job_id}?questions=true")
    out = []
    for q in d.get("questions") or []:
        kinds = [TYPES.get(f["type"], f["type"]) for f in q.get("fields") or []]
        kind = next((k for k in kinds if k != "file"), "file")
        if kind == "file":
            continue
        opts = [v["label"] for f in q.get("fields") or [] for v in f.get("values") or []]
        out.append({"question": q["label"].strip(), "type": kind, "required": q.get("required", False),
                    "options": opts, "help": strip_html(q.get("description") or "")[:300]})
    return out


def manual_path(job_id):
    return MANUAL / (job_id.replace(":", "_").replace("/", "_") + ".json")


def get_questions(job):
    """Return (questions, source). Pasted questions win over fetched ones."""
    mp = manual_path(job["id"])
    if mp.exists():
        qs = json.loads(mp.read_text())
        return [{"question": q, "type": "long text", "required": True, "options": [], "help": ""} if isinstance(q, str)
                else q for q in qs], "pasted"
    src, slug, jid = (job["id"].split(":", 2) + ["", ""])[:3]
    try:
        if src == "ashby":
            qs = ashby(slug, jid)
        elif src == "greenhouse":
            qs = greenhouse(slug, jid)
        else:
            return [], "none"
    except Exception as e:
        print(f"  could not load the application form: {str(e)[:100]}")
        return [], "none"
    return [q for q in qs if q["question"] and not BASIC.match(q["question"])], src

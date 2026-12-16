"""Fetch a job posting and its real application questions from its URL.

    python fetch_job.py <job url>

Works for Ashby (jobs.ashbyhq.com), Greenhouse (boards.greenhouse.io / job-boards.greenhouse.io)
and Lever (jobs.lever.co) links. Prints JSON: title, company, location, description, questions.
If this computer can't reach the internet, it says so; then open the link with web fetch instead.
"""
import html
import json
import re
import sys
import urllib.request

UA = {"User-Agent": "job-agent-chat/1.0"}


def get(url, data=None):
    h = dict(UA)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h), timeout=30) as r:
        return json.load(r)


def text(s):
    s = html.unescape(s or "")
    s = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", html.unescape(s))
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


BASIC = re.compile(r"^\s*(first name|last name|full name|name|preferred (first |last )?name|e-?mail|phone( number)?|"
                   r"resume|resume/cv|cv|cover letter|linkedin( profile| url)?|github|website|portfolio|location|"
                   r"city|address|current location)\s*\??\s*$", re.I)


def ashby(slug, jid):
    board = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    j = next((x for x in board.get("jobs", []) if x["id"] == jid), None)
    q = """query ApiJobPosting($o: String!, $j: String!) { jobPosting(organizationHostedJobsPageName: $o, jobPostingId: $j) {
      applicationForm { sections { fieldEntries { ... on FormFieldEntry { isRequired field } } } } } }"""
    form = get("https://jobs.ashbyhq.com/api/non-user-graphql?op=ApiJobPosting",
               {"operationName": "ApiJobPosting", "query": q, "variables": {"o": slug, "j": jid}})
    qs = []
    for sec in form["data"]["jobPosting"]["applicationForm"]["sections"]:
        for f in sec.get("fieldEntries") or []:
            fl = f.get("field") or {}
            if fl.get("type") == "File":
                continue
            qs.append({"question": (fl.get("title") or "").strip(), "type": fl.get("type"), "required": f.get("isRequired"),
                       "options": [o.get("label", "").strip() for o in fl.get("selectableValues") or []]})
    return {"company": slug, "title": (j or {}).get("title"), "location": (j or {}).get("location"),
            "description": (j or {}).get("descriptionPlain") or text((j or {}).get("descriptionHtml")), "questions": qs}


def greenhouse(slug, jid):
    j = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{jid}?questions=true")
    qs = []
    for q in j.get("questions") or []:
        types = [f["type"] for f in q.get("fields") or []]
        if all(t == "input_file" for t in types):
            continue
        qs.append({"question": q["label"].strip(), "type": types[0] if types else "", "required": q.get("required"),
                   "options": [v["label"] for f in q.get("fields") or [] for v in f.get("values") or []]})
    return {"company": j.get("company_name") or slug, "title": j.get("title"),
            "location": (j.get("location") or {}).get("name"), "description": text(j.get("content")), "questions": qs}


def lever(slug, jid):
    j = get(f"https://api.lever.co/v0/postings/{slug}/{jid}")
    lists = "\n\n".join(f"{l.get('text', '')}\n{text(l.get('content'))}" for l in j.get("lists") or [])
    return {"company": slug, "title": j.get("text"), "location": (j.get("categories") or {}).get("location"),
            "description": "\n\n".join(x for x in [j.get("descriptionPlain"), lists, j.get("additionalPlain")] if x),
            "questions": [], "note": "Lever doesn't publish its form questions; ask the user to paste them."}


def main():
    url = sys.argv[1].strip()
    m = (re.search(r"jobs\.ashbyhq\.com/([^/?#]+)/([0-9a-f-]{36})", url) and ("ashby",) or
         re.search(r"greenhouse\.io/(?:embed/job_app\?for=)?([^/?#&]+)/jobs/(\d+)", url) and ("greenhouse",) or
         re.search(r"jobs\.lever\.co/([^/?#]+)/([0-9a-f-]{36})", url) and ("lever",) or None)
    if not m:
        print(json.dumps({"error": "Not an Ashby, Greenhouse or Lever link. Open it with web fetch instead."}))
        return
    kind = m[0]
    pat = {"ashby": r"jobs\.ashbyhq\.com/([^/?#]+)/([0-9a-f-]{36})",
           "greenhouse": r"greenhouse\.io/(?:embed/job_app\?for=)?([^/?#&]+)/jobs/(\d+)",
           "lever": r"jobs\.lever\.co/([^/?#]+)/([0-9a-f-]{36})"}[kind]
    slug, jid = re.search(pat, url).groups()
    try:
        out = {"ashby": ashby, "greenhouse": greenhouse, "lever": lever}[kind](slug, jid)
    except Exception as e:
        print(json.dumps({"error": f"Couldn't reach the job board from here ({str(e)[:120]}). "
                                   "Open the link with web fetch instead, and ask the user to paste the form questions."}))
        return
    out["questions"] = [q for q in out["questions"] if q["question"] and not BASIC.match(q["question"])]
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

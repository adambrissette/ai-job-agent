"""Review dashboard. Runs on your own computer:

    python -m agent.dashboard        # then open http://localhost:8765

Shows screened jobs, lets you pick (tailor this), skip, or mark applied.
Your decisions are saved in data/decisions.json, separate from data/jobs.json, so the daily
scan never overwrites them. Refresh reloads; in a git-synced folder it also pulls and pushes.
"""
import json
import subprocess
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent.settings import HOME as ROOT
JOBS = ROOT / "data/jobs.json"
DECISIONS = ROOT / "data/decisions.json"
TAILORED = ROOT / "data/tailored"
PORT = 8765
LOCK = threading.Lock()


def load_decisions():
    return json.loads(DECISIONS.read_text()) if DECISIONS.exists() else {}


def merged_jobs():
    jobs = json.loads(JOBS.read_text()) if JOBS.exists() else []
    dec = load_decisions()
    out = []
    for j in jobs:
        if "screen" not in j:
            continue
        d = dec.get(j["id"], {})
        j = {k: v for k, v in j.items() if k != "description"}
        j["status"] = d.get("status", "new")
        j["note"] = d.get("note", "")
        j["decided_at"] = d.get("at", "")
        base = j["id"].replace(":", "_").replace("/", "_")
        j["tailored"] = (TAILORED / (base + ".md")).exists()
        j["file"] = base + (".pdf" if (TAILORED / (base + ".pdf")).exists() else ".html")
        out.append(j)
    return out


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def sync():
    """Save your decisions to GitHub and download new jobs and tailored applications."""
    msgs = []
    gitdir = ROOT / ".git"
    if not gitdir.exists():
        return "Refreshed. (To tailor picked jobs, ask Claude: \"tailor my picked jobs\".)"
    if (gitdir / "rebase-merge").exists() or (gitdir / "rebase-apply").exists():
        msgs.append("Cleaning up an unfinished earlier sync. " + git("rebase", "--abort"))
    paths = [p for p in ("data/decisions.json", "data/tailored", "data/questions") if (ROOT / p).exists()]
    if paths:
        git("add", "-A", *paths)
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", f"Review decisions {datetime.now():%Y-%m-%d %H:%M}")
        msgs.append("Saved your picks.")
    # Your decisions always win over the server copy; tailored files only come from GitHub.
    pull = subprocess.run(["git", "pull", "--rebase", "--autostash", "-X", "theirs"], cwd=ROOT,
                          capture_output=True, text=True)
    if pull.returncode != 0:
        git("rebase", "--abort")
        return "\n".join(msgs + ["Could not download updates:", (pull.stdout + pull.stderr).strip()[-600:]])
    push = subprocess.run(["git", "push"], cwd=ROOT, capture_output=True, text=True)
    if push.returncode != 0:
        return "\n".join(msgs + ["Could not send your picks to GitHub:", (push.stdout + push.stderr).strip()[-600:]])
    ahead = git("status", "-sb").splitlines()[0]
    msgs.append("Synced with GitHub." + (" (still has unsent changes)" if "ahead" in ahead else ""))
    return "\n".join(msgs)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE, "text/html")
        elif self.path == "/api/settings":
            from agent.settings import settings
            self.send(200, json.dumps({"location": settings().get("location", {}), "name": settings().get("name", "")}))
        elif self.path == "/api/rules":
            import yaml
            rp = ROOT / "config/company_rules.yaml"
            self.send(200, json.dumps(yaml.safe_load(rp.read_text()) if rp.exists() else {}))
        elif self.path == "/api/runs":
            runs = sorted((ROOT / "data/runs").glob("*.json"), reverse=True)[:14]
            self.send(200, json.dumps([json.loads(r.read_text()) for r in runs]))
        elif self.path == "/api/jobs":
            self.send(200, json.dumps(merged_jobs()))
        elif self.path.startswith("/files/"):
            name = Path(self.path).name
            p = TAILORED / name
            if p.exists() and p.suffix in (".pdf", ".html"):
                self.send(200, p.read_bytes(), "application/pdf" if p.suffix == ".pdf" else "text/html")
            else:
                self.send(404, "not found", "text/plain")
        elif self.path.startswith("/api/tailored/"):
            from urllib.parse import unquote
            name = unquote(self.path.rsplit("/", 1)[-1]).replace(":", "_").replace("/", "_") + ".md"
            p = TAILORED / name
            self.send(200 if p.exists() else 404, p.read_text() if p.exists() else "", "text/plain")
        else:
            self.send(404, "{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        if self.path == "/api/decide":
            with LOCK:
                dec = load_decisions()
                entry = dec.setdefault(body["id"], {})
                entry["status"] = body["status"]
                entry["at"] = datetime.now().isoformat(timespec="seconds")
                if "note" in body:
                    entry["note"] = body["note"]
                if body["status"] == "new":
                    dec.pop(body["id"], None)
                DECISIONS.write_text(json.dumps(dec, indent=1))
            self.send(200, '{"ok": true}')
        elif self.path in ("/api/questions", "/api/retailor"):
            base = body["id"].replace(":", "_").replace("/", "_")
            if self.path == "/api/questions":
                qs = [l.strip(" -•\t") for l in body.get("text", "").splitlines() if len(l.strip()) > 3]
                qdir = ROOT / "data/questions"
                qdir.mkdir(parents=True, exist_ok=True)
                (qdir / f"{base}.json").write_text(json.dumps(qs, indent=1, ensure_ascii=False))
            for ext in (".md", ".html", ".pdf"):
                (TAILORED / f"{base}{ext}").unlink(missing_ok=True)
            self.send(200, '{"ok": true}')
        elif self.path == "/api/sync":
            self.send(200, json.dumps({"log": sync()}))
        else:
            self.send(404, "{}")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job Review</title>
<link href="https://fonts.googleapis.com/css2?family=Red+Hat+Display:wght@700;800&family=Red+Hat+Text:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#eef1f7,#070f26);--panel:light-dark(#fff,#0f1c3d);--ink:light-dark(#0b1f4b,#e6ebf7);--soft:light-dark(#55627f,#9fabc8);--line:light-dark(#d9deea,#24345c);--blue:#0b1f4b;--mag:#e0115f;--green:light-dark(#127a4a,#4fd39a);--gsoft:light-dark(#e3f5ec,#0f2f22);--amber:light-dark(#9a5b00,#f2b75a);--asoft:light-dark(#fff2dc,#33240c);--grey:light-dark(#eef0f5,#1a2747)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Red Hat Text",system-ui,sans-serif}
header{background:var(--blue);color:#fff;padding:18px max(4vw,16px) 0}
h1{font:800 30px/1.1 "Red Hat Display",sans-serif;margin:0 0 4px;letter-spacing:-.02em}
.sub{color:#cfd8ee;font-size:14px;margin-bottom:14px}
.tabs{display:flex;gap:4px;flex-wrap:wrap}
.tabs button{background:transparent;color:#cfd8ee;border:0;border-radius:8px 8px 0 0;padding:10px 14px;font:600 15px "Red Hat Text",sans-serif;cursor:pointer;min-height:44px}
.tabs button.on{background:var(--bg);color:var(--ink)}
.tabs b{font-weight:600;opacity:.7;margin-left:4px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:14px max(4vw,16px)}
.chip{border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:99px;padding:6px 12px;font:500 14px "Red Hat Text",sans-serif;cursor:pointer;min-height:36px}
.chip.on{background:var(--mag);border-color:var(--mag);color:#fff}
input[type=search]{font:16px "Red Hat Text",sans-serif;padding:8px 12px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--ink);min-width:200px;flex:1;max-width:340px}
.spacer{flex:1}
button.act{font:600 14px "Red Hat Text",sans-serif;min-height:40px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
button.go{background:var(--mag);border-color:var(--mag);color:#fff}
button:focus-visible{outline:3px solid var(--mag);outline-offset:2px}
main{padding:0 max(4vw,16px) 40px;display:grid;gap:12px;max-width:1100px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;display:grid;grid-template-columns:64px minmax(0,1fr);gap:4px 16px}
.fit{grid-row:span 2;border:2px solid var(--line);border-radius:10px;text-align:center;padding:6px 0;height:max-content}
.fit b{display:block;font:800 26px/1.1 "Red Hat Display",sans-serif}
.fit span{font-size:12px;color:var(--soft)}
.fit.hi{border-color:var(--green)}.fit.hi b{color:var(--green)}
.fit.mid{border-color:var(--amber)}.fit.mid b{color:var(--amber)}
.top h2{font:700 19px/1.25 "Red Hat Display",sans-serif;margin:0}
.top h2 a{color:inherit}
.meta{display:flex;flex-wrap:wrap;gap:6px 14px;color:var(--soft);font-size:14px;margin-top:4px}
.pill{display:inline-block;padding:1px 9px;border-radius:99px;font-size:13px;font-weight:600;background:var(--grey);color:var(--ink)}
.pill.near{background:var(--gsoft);color:var(--green)}
.pill.rem{background:var(--asoft);color:var(--amber)}
.body p{margin:8px 0}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:4px 20px}
.cols h3{font-size:13px;margin:6px 0 2px;color:var(--soft);font-weight:600}
.cols ul{margin:0;padding-left:18px}
.btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;align-items:center}
.btns .st{color:var(--soft);font-size:13px;margin-left:auto}
.limit{margin:8px 0;padding:8px 12px;border-radius:8px;font-size:14px;background:var(--asoft);color:var(--amber)}
.limit.at{background:var(--mag);color:#fff}
.also a{color:inherit}
.pill.new{background:var(--mag);color:#fff}
.pill.closed{background:var(--grey);color:var(--soft);text-decoration:line-through}
.card.day{grid-template-columns:minmax(0,1fr)}
.card.day h3{font-size:15px;margin:14px 0 4px;color:var(--ink)}
.card.day ul{margin:0;padding-left:18px}.card.day li{margin:3px 0}
.muted{color:var(--soft);font-size:14px}
details.qs{margin-top:10px}details.qs summary{cursor:pointer;color:var(--soft);font-size:14px}
details.qs textarea{width:100%;font:15px/1.4 "Red Hat Text",sans-serif;padding:10px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--ink)}
.empty{padding:40px;text-align:center;color:var(--soft)}
pre{white-space:pre-wrap;background:var(--grey);padding:12px;border-radius:8px;max-height:420px;overflow:auto}
#log{white-space:pre-wrap;font-size:13px;color:var(--soft);padding:0 max(4vw,16px)}
@media(max-width:600px){.card{grid-template-columns:minmax(0,1fr)}.fit{grid-row:auto;display:flex;gap:8px;align-items:center;justify-content:center}}
</style></head><body>
<header>
  <h1>Job review</h1>
  <div class="sub" id="sub">Loading…</div>
  <nav class="tabs" id="tabs"></nav>
</header>
<div class="bar" id="areas"></div>
<div class="bar">
  <input type="search" id="q" placeholder="Search company or role">
  <label class="chip"><input type="checkbox" id="showskip"> Show jobs the AI scored low</label>
  <span class="spacer"></span>
  <button class="act" id="sync" type="button">Refresh</button>
</div>
<div id="log"></div>
<main id="list"></main>
<script>
{
const TABS=[["changes","Daily changes"],["new","To review"],["picked","Picked (to tailor)"],["applied","Applied"],["interview","Interviewing"],["rejected","Rejected / closed"],["skipped","Skipped"]];
let AREAS=["All"],NEAR="",HUB="";
let jobs=[],runs=[],rules={},tab="new",areaF="All";
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const areaOf=j=>j.area||"Unknown";
const areaKey=a=>HUB&&a.startsWith(HUB)?HUB:a;
function visible(){
  const q=$("q").value.toLowerCase(),low=$("showskip").checked;
  return jobs.filter(j=>j.status===tab&&(areaF==="All"||areaKey(areaOf(j))===areaF)
    &&(low||tab!=="new"||j.screen.verdict!=="skip")
    &&(!q||(j.company+" "+j.title).toLowerCase().includes(q)))
    .sort((a,b)=>["applied","interview","rejected","skipped"].includes(tab)
      ? String(b.decided_at).localeCompare(String(a.decided_at))       // most recent first
      : b.screen.fit-a.screen.fit||String(b.posted).localeCompare(String(a.posted)));
}
function pillClass(a){return (NEAR&&a===NEAR)||(HUB&&a.startsWith(HUB))?"near":a.startsWith("Remote")?"rem":""}
function companyNote(j){
  // How many times you've applied to this company recently, and whether it caps applications
  const r=rules[j.company]||{},win=(r.window_days||60)*864e5,now=Date.now();
  const mine=jobs.filter(x=>x.company===j.company&&["applied","interview","rejected"].includes(x.status)&&x.decided_at&&now-new Date(x.decided_at)<win);
  if(!mine.length||(j.status==="applied"&&mine.length<2&&!r.max))return "";
  const n=mine.length,at=r.max&&n>=r.max;
  let txt=`You've applied to ${n} ${esc(j.company)} role${n>1?"s":""} in the last ${r.window_days||60} days.`;
  if(r.max){const next=new Date(Math.min(...mine.map(x=>new Date(x.decided_at)))+win);
    txt+=at?` ${esc(j.company)} allows ${r.max} per ${r.window_days} days, so new applications will be blocked until about ${next.toLocaleDateString(undefined,{month:"short",day:"numeric"})}.`
           :` ${esc(j.company)} allows ${r.max} per ${r.window_days} days: choose your best ones.`}
  return `<div class="limit${at?" at":""}">${txt}</div>`;
}
function alsoLine(j){
  // Same job posted several times (other cities or extra requisitions): list each place once
  const extra=j.also_at||[];if(!extra.length)return "";
  const me=(j.location||"").split("|")[0].trim(),seen=new Set([me]),places=[];
  extra.forEach(o=>{const l=(o.location||"").split("|")[0].trim();if(l&&!seen.has(l)){seen.add(l);places.push(`<a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(l)}</a>`)}});
  const n=extra.length+1;
  return `<span class="also">Posted ${n} times${places.length?`, also in ${places.slice(0,6).join(", ")}${places.length>6?` and ${places.length-6} more`:""}`:" in the same place"}. Same job, so apply once.</span>`;
}
function docs(j){
  // The resume and answers you sent, kept with the job after you apply (handy before an interview)
  return j.tailored?`<button class="act" data-view="${esc(j.id)}" type="button">View resume and answers</button><a class="act" style="display:inline-flex;align-items:center;text-decoration:none" href="/files/${esc(j.file)}" target="_blank">Resume PDF</a>`:"";
}
function card(j){
  const s=j.screen,f=s.fit,cls=f>=60?"hi":f>=45?"mid":"";
  const b=(st,label,go)=>`<button class="act${go?" go":""}" data-id="${esc(j.id)}" data-st="${st}" type="button">${label}</button>`;
  let acts="";
  if(j.status==="new")acts=b("picked","Pick: tailor this",1)+b("skipped","Skip");
  else if(j.status==="picked")acts=(j.tailored?`<button class="act" data-view="${esc(j.id)}" type="button">View resume and answers</button><a class="act" style="display:inline-flex;align-items:center;text-decoration:none" href="/files/${esc(j.file)}" target="_blank">Resume PDF</a>`:`<span class="st" style="margin:0">Not tailored yet. Ask Claude: \"tailor my picked jobs\", then click Refresh.</span>`)+b("applied","Mark applied",1)+b("new","Undo");
  else if(j.status==="applied")acts=docs(j)+b("interview","Got an interview",1)+b("rejected","Rejected / closed")+b("picked","Undo");
  else if(j.status==="interview")acts=docs(j)+b("rejected","Rejected / closed")+b("applied","Back to Applied");
  else if(j.status==="rejected")acts=docs(j)+b("applied","Move back to Applied")+b("interview","Move to Interviewing");
  else acts=b("new","Move back to review");
  return `<article class="card"><div class="fit ${cls}"><b>${f}</b><span>fit</span></div>
  <div class="top"><h2>${isNew(j)?'<span class="pill new">New</span> ':''}${j.closed?'<span class="pill closed">Posting closed</span> ':''}<a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a> · ${esc(j.company)}</h2>
  <div class="meta"><span class="pill ${pillClass(areaOf(j))}">${esc(areaOf(j))}</span><span>${esc(s.work_setup)}</span><span>${esc(s.pay)}</span><span>${esc(s.level)}</span><span>Posted ${esc(j.posted||"?")}</span>${alsoLine(j)}${j.decided_at&&j.status!=="new"?`<span>${{picked:"Picked",applied:"Applied",interview:"Interview",rejected:"Closed",skipped:"Skipped"}[j.status]||""} ${esc(new Date(j.decided_at).toLocaleDateString(undefined,{month:"short",day:"numeric"}))}</span>`:""}</div></div>
  <div class="body">${!["applied","interview","rejected"].includes(j.status)||rules[j.company]?companyNote(j):""}<p>${esc(s.summary)}</p>
  <div class="cols"><div><h3>Why you fit</h3><ul>${s.why_fit.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>
  <div><h3>Gaps</h3><ul>${(s.gaps.length?s.gaps:["None noted"]).map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div></div>
  <div class="btns">${acts}<a class="act" style="display:inline-flex;align-items:center;text-decoration:none" href="${esc(j.url)}" target="_blank" rel="noopener">Open posting</a><span class="st">${s.track.replace("_"," ")} · ${esc(s.verdict)}</span></div>
  ${j.status==="picked"?`<details class="qs"><summary>Questions on the form don't match? Paste them here</summary>
    <p class="muted">Copy each question from the application form, one per line, then save. Then ask Claude to "tailor my picked jobs" and it rewrites the answers for these exact questions.</p>
    <textarea id="q_${esc(j.id)}" rows="6" placeholder="Why do you want to work here?&#10;Describe a time you…"></textarea>
    <div class="btns"><button class="act go" data-qsave="${esc(j.id)}" type="button">Save questions and re-tailor</button>
    <button class="act" data-retailor="${esc(j.id)}" type="button">Just re-tailor</button></div></details>`:""}
  <div class="tail"></div></div></article>`;
}
const latestRun=()=>runs.length?runs[0].date:"";
const isNew=j=>j.first_seen&&j.first_seen>=latestRun()&&!j.closed;
function li(x){return `<li><b>${x.fit??"–"}</b> · <a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a> · ${esc(x.company)} <span class="pill ${pillClass(x.area||"")}">${esc(x.area||"?")}</span>${x.yours?` <i>(you ${esc(x.yours)} this)</i>`:""}</li>`}
function changes(){
  if(!runs.length)return `<div class="empty">No runs logged yet. The next morning run will show up here.</div>`;
  return runs.map(r=>{
    const good=(r.screened||[]).filter(x=>x.verdict!=="skip").sort((a,b)=>b.fit-a.fit);
    const low=(r.screened||[]).length-good.length;
    const closed=r.closed||[];
    const sum=r.postings?`Checked ${r.companies} companies and ${Number(r.postings).toLocaleString()} postings. `:"";
    return `<article class="card day"><div class="top" style="grid-column:1/-1"><h2>${esc(new Date(r.date+"T12:00").toLocaleDateString(undefined,{weekday:"long",month:"long",day:"numeric"}))}</h2>
    <div class="meta"><span>${sum}${(r.new||[]).length} new match${(r.new||[]).length===1?"":"es"} passed the filter · ${(r.screened||[]).length} screened by AI${r.cost_usd!=null?` ($${Number(r.cost_usd).toFixed(3)})`:""} · ${closed.length} posting${closed.length===1?"":"s"} closed</span></div></div>
    <div class="body" style="grid-column:1/-1">
      <h3>New and worth a look (${good.length})</h3>${good.length?`<ul>${good.map(li).join("")}</ul>`:"<p>None today.</p>"}
      ${low?`<p class="muted">${low} more were screened as low fit (tick "Show jobs the AI scored low" in To review to see them).</p>`:""}
      <h3>Postings taken down (${closed.length})</h3>${closed.length?`<ul>${closed.map(li).join("")}</ul><p class="muted">Usually means the role was filled or paused. Jobs you picked, skipped or applied to stay on your dashboard, marked "Posting closed".</p>`:"<p>None.</p>"}
    </div></article>`}).join("");
}
function render(){
  const low=$("showskip").checked;
  const shown=j=>low||j.status!=="new"||j.screen.verdict!=="skip";
  const counts={};jobs.filter(shown).forEach(j=>counts[j.status]=(counts[j.status]||0)+1);
  $("tabs").innerHTML=TABS.map(([k,l])=>`<button type="button" data-tab="${k}" class="${k===tab?"on":""}">${l}${k==="changes"?"":`<b>${counts[k]||0}</b>`}</button>`).join("");
  if(tab==="changes"){$("areas").innerHTML="";$("list").innerHTML=changes();
    $("sub").textContent=`Last run: ${latestRun()||"none yet"}`;return}
  const pool=jobs.filter(j=>j.status===tab&&shown(j));
  $("areas").innerHTML=AREAS.map(a=>{const n=a==="All"?pool.length:pool.filter(j=>areaKey(areaOf(j))===a).length;
    return `<button type="button" class="chip${a===areaF?" on":""}" data-area="${esc(a)}">${esc(a)} (${n})</button>`}).join("");
  const v=visible();
  $("list").innerHTML=v.length?v.map(card).join(""):`<div class="empty">Nothing here right now.</div>`;
  const good=jobs.filter(j=>j.status==="new"&&j.screen.verdict!=="skip").length;
  $("sub").textContent=`${good} worth a look · ${counts.picked||0} picked · ${counts.applied||0} applied · ${jobs.length} screened in total`;
}
async function load(){
  let st;
  [jobs,runs,rules,st]=await Promise.all([fetch("/api/jobs").then(r=>r.json()),fetch("/api/runs").then(r=>r.json()),fetch("/api/rules").then(r=>r.json()).catch(()=>({})),fetch("/api/settings").then(r=>r.json()).catch(()=>({location:{}}))]);
  const L=st.location||{},home=L.home_country||"";NEAR=L.near_label||"";HUB=L.hub_city||"";
  AREAS=["All",NEAR,HUB,home&&`Remote (${home})`,home&&`Elsewhere in ${home}`,"Remote (US)","Remote","United States"].filter(Boolean);
  const nNew=jobs.filter(j=>j.status==="new"&&isNew(j)&&j.screen.verdict!=="skip").length;
  document.title=nNew?`(${nNew} new) Job review`:"Job review";render()}
document.addEventListener("click",async e=>{
  const t=e.target.closest("button");if(!t)return;
  if(t.dataset.tab){tab=t.dataset.tab;areaF="All";render()}
  else if(t.dataset.area){areaF=t.dataset.area;render()}
  else if(t.dataset.st){
    await fetch("/api/decide",{method:"POST",body:JSON.stringify({id:t.dataset.id,status:t.dataset.st})});
    const j=jobs.find(x=>x.id===t.dataset.id);if(j)j.status=t.dataset.st;render()}
  else if(t.dataset.view){
    const box=t.closest(".card").querySelector(".tail");
    const r=await fetch("/api/tailored/"+encodeURIComponent(t.dataset.view));
    box.innerHTML=r.ok?`<pre>${esc(await r.text())}</pre>`:"Not tailored yet."}
  else if(t.dataset.qsave||t.dataset.retailor){
    const id=t.dataset.qsave||t.dataset.retailor;
    const text=t.dataset.qsave?document.getElementById("q_"+id).value:"";
    if(t.dataset.qsave&&!text.trim()){alert("Paste at least one question first.");return}
    await fetch(t.dataset.qsave?"/api/questions":"/api/retailor",{method:"POST",body:JSON.stringify({id,text})});
    const j=jobs.find(x=>x.id===id);if(j)j.tailored=false;render();
    $("log").textContent="Saved. Now ask Claude: \"tailor my picked jobs\", then click Refresh."}
  else if(t.id==="sync"){t.disabled=true;t.textContent="Syncing…";
    const r=await (await fetch("/api/sync",{method:"POST"})).json();
    $("log").textContent=r.log;t.disabled=false;t.textContent="Refresh";load()}
});
$("q").addEventListener("input",render);$("showskip").addEventListener("change",render);
load();
}
</script></body></html>"""


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"Dashboard running at {url}  (Ctrl+C to stop)")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    srv.serve_forever()


if __name__ == "__main__":
    main()

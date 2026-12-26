"""Builds the overview page from the issues of this repository. Python standard library only."""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = json.loads((ROOT / "labels.json").read_text(encoding="utf-8"))          # the only list of status, traffic light and tags
STATUS = {x["name"][8:]: x for x in LABELS if x["name"].startswith("status: ")}
TAGS = [x["name"][5:] for x in LABELS if x["name"].startswith("tag: ")]
LIGHTS = {x["light"]: x["color"] for x in STATUS.values()}
SYMBOL = {"new": "●", "seen": "◉", "question": "?", "in progress": "→", "solved": "✓", "rejected": "✗", "duplicate": "="}
DONE = [s for s, x in STATUS.items() if x["light"] in ("solved", "rejected", "duplicate")]      # a closed issue has one of these
OLD_STATUS = {w[8:]: s for s, x in STATUS.items() for w in x["was"]}
EDITION = ("release", "beta")
OLD_AREA = {"events / code": "Event", "ships / graphics": "3D (Models)"} | {w[6:]: x["name"][5:] for x in LABELS for w in x.get("was", []) if w.startswith("area: ")}
IMAGE = re.compile(r'!\[[^\]]*\]\((https://[^)\s]+)\)|<img[^>]*?src="(https://[^"]+)"[^>]*>')
LINK = re.compile(r"\[([^\]\n]+)\]\((https://github\.com/(?:user-attachments/files/|[\w.\-]+/[\w.\-]+/(?:blob|files)/)[\w./%\-]+)\)")
DATE = re.compile(r"\d{4}-\d\d-\d\d\Z")
DISCORD = re.compile(r"https://discord\.com/channels/[\d/]+\Z")
SAFE_IMAGE = re.compile(r"https://(?:github\.com/user-attachments/|user-images\.githubusercontent\.com/|raw\.githubusercontent\.com/)[\w./%\-?=&]+\Z")


def fetch_pages(url: str, token: str) -> list[dict]:
    out, page = [], 1
    while True:
        req = urllib.request.Request(f"{url}{'&' if '?' in url else '?'}per_page=100&page={page}",
                                     headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})})
        with urllib.request.urlopen(req, timeout=60) as r:
            got = json.load(r)
        out += got
        if len(got) < 100:
            return out
        page += 1


def fetch(repo: str, token: str, notes: bool = False) -> list[dict]:
    """All reports. notes: with their comments."""
    api = f"https://api.github.com/repos/{repo}/issues"
    out = [i for i in fetch_pages(f"{api}?state=all", token) if "pull_request" not in i]
    if notes:
        by = {}
        for c in fetch_pages(f"{api}/comments?sort=created&direction=asc", token):
            by.setdefault(c["issue_url"].rsplit("/", 1)[1], []).append(c)
        for i in out:
            i["notes"] = by.get(str(i["number"]), [])
    return out


def sections(body: str) -> dict[str, str]:
    """GitHub writes a form as '### Label' followed by the answer."""
    parts = re.split(r"^### +(.+?)\s*$", re.sub(r"<!--.*?-->", "", (body or "").replace("\r\n", "\n"), flags=re.S), flags=re.M)
    out = {k.strip().lower(): v.strip() for k, v in zip(parts[1::2], parts[2::2])}
    if parts[0].strip():
        out.setdefault("summary", parts[0].strip())
    return {k: v for k, v in out.items() if v and v != "_No response_"}


def label(issue: dict, kind: str) -> str:
    return next((x["name"].split(":", 1)[1].strip() for x in issue.get("labels", []) if x["name"].startswith(kind + ":")), "")


def status_name(s: str) -> str:
    """Our name for a status, also from the name in Discord or in the tool. Empty = unknown."""
    s = " ".join(s.split()).casefold()
    return OLD_STATUS.get(s) or next((n for n, x in STATUS.items() if s and s in (n, x["show"].casefold(), x["tool"].casefold())), "")


def tags_in(body: str) -> list[str]:
    """Tags in the text of a report: from the form, or from a line “Tags: Bug, Event”. Unknown ones are left out."""
    s = sections(body)
    line = re.search(r"^\**Tags:\**[ \t]*(.+)$", body or "", flags=re.M | re.I)
    want = [t.strip().casefold() for t in (s.get("tags") or (line[1] if line else "")).split(",")]
    area = s.get("area", "").lower()
    return [t for t in TAGS if t.casefold() in want] or ([OLD_AREA[area]] if area in OLD_AREA else [])


def is_suggestion(issue: dict) -> bool:
    return label(issue, "kind") == "suggestion" or issue["title"].startswith("[Suggestion]")


FIELDS = (("summary", "Summary"), ("problem", "Problem"), ("now", "Now"), ("idea", "Suggestion"), ("why", "Why"), ("cause", "Cause"), ("fix", "Suggested fix"), ("images", "Screenshots"))
FACTS = (("where", "What / Where"), ("mode", "Game mode"), ("os", "OS"), ("map", "Map"), ("empire", "Empire"), ("year", "Year"), ("recent_action", "Recent action"), ("recent_event", "Recent event"),
         ("save", "Save game"), ("save_start", "Mod version at the start of the save game"))


def report(issue: dict) -> dict:
    s = sections(issue.get("body") or "")
    status, closed = status_name(label(issue, "status")), issue["state"] == "closed"
    if not status or (status not in DONE and closed):
        status = {"not_planned": "rejected", "duplicate": "duplicate"}.get(issue.get("state_reason") or "", "fixed") if closed else "open"
    login = (issue.get("user") or {}).get("login", "")
    bot = login == "github-actions[bot]"                     # only imported reports may name another reporter
    version = s.get("mod version", "")
    listed = re.match(r"(.+?) \((release|beta)\)\Z", version)
    version = listed[1] if listed else version
    edition = (label(issue, "edition") or s.get("edition", "")).lower()
    edition = "release" if edition == "public" else edition
    pick = lambda value, other: s.get(other, "") if value.lower() in ("", "other") else value
    suggestion = is_suggestion(issue)
    return {"number": issue["number"], "title": re.sub(r"^\[(?:Bug|Suggestion)\]", "", issue["title"]).strip(), "kind": "suggestion" if suggestion else "bug",
            "status": status, "light": STATUS[status]["light"], "tags": [x["name"][5:] for x in issue.get("labels", []) if x["name"].startswith("tag: ")] or tags_in(issue.get("body") or ""),
            "edition": edition if edition in EDITION else listed[2] if listed else "", "mod_version": pick(version, "other mod version")[:60], "game_version": pick(s.get("stellaris version", ""), "other stellaris version")[:30],
            "fixed_in": s.get("fixed in", "")[:60] if status in ("fixed", "fixed in dev", "pending beta testing") else "", "closed": (issue.get("closed_at") or "")[:10] if closed else "",
            "reporter": s["reported by"][:60] if bot and s.get("reported by") else login, "bot": bot, "created": s["reported on"] if bot and DATE.match(s.get("reported on", "")) else issue["created_at"][:10], "updated": issue["updated_at"][:10],
            "comments": issue.get("comments", 0), "url": issue["html_url"],
            "discord": s.get("discord", "") if DISCORD.match(s.get("discord", "")) else "",
            **{k: s.get(n.lower(), "") for k, n in FIELDS + FACTS},
            "files": [{"name": m[1], "url": m[2]} for m in LINK.finditer(s.get("attachments", ""))],
            "notes": [{"by": (c.get("user") or {}).get("login", ""), "team": c.get("author_association") in ("OWNER", "MEMBER", "COLLABORATOR"), "date": c["created_at"][:10], "text": c.get("body") or ""} for c in issue.get("notes", [])]}


def text(s: str) -> str:
    """User text as HTML: everything escaped, only code, bold, line breaks and GitHub images survive."""
    images = [u for m in IMAGE.finditer(s) if SAFE_IMAGE.match(u := m[1] or m[2])]
    out = ""
    for n, part in enumerate(re.split(r"^```[^\n]*\n(.*?)\n?^```[ \t]*$", IMAGE.sub("", s).strip(), flags=re.M | re.S)):
        part = html.escape(part)
        if n % 2:
            out += f"<pre>{part}</pre>"
        elif part.strip():
            part = re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", re.sub(r"`([^`\n]+)`", r"<code>\1</code>", part.strip("\n")))
            out += f'<div class="text">{part}</div>'
    return out + "".join(f'<a href="{html.escape(u)}"><img loading="lazy" alt="Screenshot" src="{html.escape(u)}"></a>' for u in images)


CSS = """:root{color-scheme:light dark;--bg:#f6f7f9;--fg:#1b1f24;--mut:#59636e;--card:#fff;--line:#d5dae0;--acc:#0b5cad}
@media(prefers-color-scheme:dark){:root{--bg:#12161c;--fg:#e6e9ed;--mut:#9aa5b1;--card:#1b212a;--line:#323b47;--acc:#7ab8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:24px 16px}
h1{margin:0 0 4px;font-size:1.6rem;overflow-wrap:anywhere}a{color:var(--acc)}.mut{color:var(--mut)}.bar{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}
input,select{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);max-width:100%}input{flex:1 1 240px}
.item{display:block;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin:8px 0;text-decoration:none;color:inherit}.item:hover{border-color:var(--acc)}
.item b{overflow-wrap:anywhere}.tag{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:0 9px;font-size:.85rem;margin-right:6px;white-space:nowrap}
section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}
.item{border-left:6px solid var(--light)}.light{background:var(--light);border-color:var(--light);color:#fff;font-weight:600}.l-new{--light:#b34700}.l-seen{--light:#f2c200}.l-question{--light:#1f3fa8}.l-in-progress{--light:#7cc8f5}.l-solved{--light:#1a7f37}.l-rejected{--light:#8c1c3a}.l-duplicate{--light:#6b747d}
.light.l-seen,.light.l-in-progress{color:#1b1f24}.lights{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0}.lights button{font:inherit;font-weight:600;padding:6px 14px;border:2px solid transparent;border-radius:99px;cursor:pointer}
.lights button[aria-pressed=true]{outline:3px solid var(--acc);outline-offset:2px}label.rx{display:flex;align-items:center;gap:6px;white-space:nowrap}label.rx input{flex:none}.bad{border-color:#d1242f}dl{display:grid;grid-template-columns:max-content 1fr;gap:2px 16px;margin:0}dt{color:var(--mut)}dd{margin:0;overflow-wrap:anywhere}
.note{border-top:1px solid var(--line);padding:8px 0}.note:first-of-type{border:0}
h2{font-size:1.05rem;margin:0 0 6px}.text{white-space:pre-wrap;overflow-wrap:anywhere}code{background:var(--bg);padding:1px 4px;border-radius:4px}pre{background:var(--bg);padding:10px;border-radius:6px;overflow-x:auto;font-size:.88rem}img{max-width:100%;border-radius:6px;margin-top:8px}[hidden]{display:none!important}"""


def shell(title: str, body: str, css: str) -> str:
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>'
            f'<link rel="stylesheet" href="{css}"></head><body><main>{body}</main></body></html>')


def pill(r: dict) -> str:
    """Traffic light, always with the word."""
    show, light = STATUS[r["status"]]["show"], r["light"]
    when = " ".join(x for x in (r["closed"] if r["status"] == "fixed" else "", f'in {r["fixed_in"]}' if r["fixed_in"] else "") if x)
    return f'<span class="tag light l-{light.replace(" ", "-")}" title="{html.escape(STATUS[r["status"]]["description"], quote=True)}">{SYMBOL[light]} {html.escape(" · ".join(x for x in (show, when) if x))}</span>'


def tags(r: dict) -> str:
    small = lambda s: f'<span class="tag">{html.escape(s)}</span>'
    game = f' · Stellaris {html.escape(r["game_version"])}' if r["game_version"] else ""
    return (pill(r) + ("<b>" + small("Suggestion") + "</b>" if r["kind"] == "suggestion" else "") + "".join(small(t) for t in r["tags"]) + small(r["edition"] or "edition unknown")
            + f'<span class="mut">#{r["number"]} · {html.escape(r["mod_version"] or "version unknown")}{game} · {html.escape(r["reporter"])} · {r["created"]}</span>')


SCRIPT = r"""const q=i=>document.getElementById(i),S=["status","tag","kind","edition","version","stellaris","reporter"],L=document.querySelectorAll(".lights button"),I=[...document.querySelectorAll(".item")];let light="";
function f(){const t=q("find").value,r=q("rx").checked;let test,bad=false;if(r){try{const x=new RegExp(t,"i");test=s=>x.test(s)}catch{bad=true;test=()=>true}}else{const w=t.toLowerCase().split(/\s+/).filter(Boolean);test=s=>w.every(x=>s.toLowerCase().includes(x))}
let n=0;const c={};for(const e of I){const d=e.dataset,base=test(d.find)&&S.every(s=>!q(s).value||(s==="tag"?d.tag.split("|").includes(q(s).value):d[s]===q(s).value));if(base)c[d.light]=(c[d.light]||0)+1;const ok=base&&(!light||d.light===light);e.hidden=!ok;n+=ok}
for(const b of L){b.setAttribute("aria-pressed",b.dataset.light===light);b.lastElementChild.textContent=c[b.dataset.light]||0}
q("find").classList.toggle("bad",bad);q("count").textContent=(bad?"This pattern is not valid. ":"")+n+(n===1?" report":" reports")}
for(const i of ["find","rx",...S])q(i).addEventListener("input",f);for(const b of L)b.addEventListener("click",()=>{light=light===b.dataset.light?"":b.dataset.light;f()});f()"""


def index(rows: list[dict], repo: str) -> str:
    esc = lambda s: html.escape(s, quote=True)
    choice = lambda name, values: f'<select id="{name}" aria-label="{name}"><option value="">All: {name.replace("stellaris", "Stellaris")}</option>' + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in values) + "</select>"
    same = lambda values: [(v, v) for v in values]
    uniq = lambda k: same(sorted({r[k] for r in rows if r[k]}))
    lights = "".join(f'<button type="button" class="light l-{x.replace(" ", "-")}" data-light="{x}" aria-pressed="false">{SYMBOL[x]} {x.capitalize()} <span>{sum(r["light"] == x for r in rows)}</span></button>' for x in LIGHTS)
    find = lambda r: " ".join([r["title"], *(r[k] for k in ("summary", "cause", "idea", "where", "recent_event", "empire", "fixed_in")), *r["tags"], f'#{r["number"]}'])
    items = "".join(f'<a class="item l-{r["light"].replace(" ", "-")}" href="report/{r["number"]}.html" data-light="{r["light"]}" data-status="{r["status"]}" data-tag="{esc("|".join(r["tags"]))}" data-kind="{r["kind"]}" data-edition="{r["edition"]}" '
                    f'data-version="{esc(r["mod_version"])}" data-stellaris="{esc(r["game_version"])}" data-reporter="{esc(r["reporter"])}" data-find="{esc(find(r))}"><b>{esc(r["title"])}</b><br>{tags(r)}</a>' for r in rows)
    return shell("STNH Reports", f'''<h1>STNH Reports</h1><p class="mut">Bug reports and suggestions for Star Trek New Horizons. <a href="https://github.com/{esc(repo)}/issues/new/choose">New report</a> · <a href="https://github.com/{esc(repo)}/blob/main/HOWTO.md">How to report</a></p>
<div class="lights" role="group" aria-label="Traffic light">{lights}</div>
<div class="bar"><input id="find" type="search" placeholder="Words from title, event ID, key …" aria-label="Search"><label class="rx" title="Search with a regular expression, e.g. STH_(borg|undine)\\.\\d+"><input id="rx" type="checkbox">RegEx</label>
{choice("status", [(n, x["show"]) for n, x in STATUS.items()])}{choice("tag", same(TAGS))}{choice("kind", [("bug", "Bug reports"), ("suggestion", "Suggestions")])}{choice("edition", same(EDITION))}{choice("version", uniq("mod_version"))}{choice("stellaris", uniq("game_version"))}{choice("reporter", uniq("reporter"))}</div>
<p class="mut" id="count" aria-live="polite">{len(rows)} reports</p><div id="list">{items}</div>
<script>{SCRIPT}</script>''', "style.css")


def page(r: dict) -> str:
    discord = f' · <a href="{html.escape(r["discord"], quote=True)}">Discord</a>' if r["discord"] else ""
    esc = lambda s: html.escape(s, quote=True)
    facts = "".join(f"<dt>{esc(h)}</dt><dd>{esc(r[k])}</dd>" for k, h in FACTS if r[k])
    body = (f"<section><dl>{facts}</dl></section>" if facts else "") + "".join(f"<section><h2>{h}</h2>{t}</section>" for k, h in FIELDS if (t := text(r[k])))
    if r["files"]:
        body += "<section><h2>Attachments</h2>" + "<br>".join(f'<a href="{html.escape(f["url"], quote=True)}">{html.escape(f["name"])}</a>' for f in r["files"]) + "</section>"
    notes = "".join(f'<div class="note"><b>{esc(n["by"])}</b>{" <span class=tag>Team</span>" if n["team"] else ""} <span class="mut">{n["date"]}</span>{text(n["text"])}</div>' for n in r["notes"])
    body += f'<section><h2>Notes</h2>{notes or "<p class=mut>None yet.</p>"}<p><a href="{esc(r["url"])}">Write a note on GitHub</a></p></section>'
    return shell(f'#{r["number"]} {r["title"]}', f'<p><a href="../index.html">← All reports</a></p><h1>{html.escape(r["title"])}</h1><p>{tags(r)}</p>{body}'
                 f'<p><a href="{html.escape(r["url"], quote=True)}">Open on GitHub</a> <span class="mut">({r["comments"]} comments)</span>{discord}</p>', "../style.css")


def build(issues: list[dict], repo: str, out: Path) -> list[dict]:
    rows = sorted((report(i) for i in issues), key=lambda r: -r["number"])
    (out / "report").mkdir(parents=True, exist_ok=True)
    (out / "style.css").write_text(CSS, encoding="utf-8")
    (out / "index.html").write_text(index(rows, repo), encoding="utf-8")
    (out / "index.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "llms.txt").write_text("# STNH Reports\n\nBug reports for Star Trek New Horizons, written by testers. Full data: index.json\n\n"
                                  + "".join(f'- #{r["number"]} [{r["light"]}: {STATUS[r["status"]]["show"]}] {" ".join(r["title"].split())} ({r["kind"]}, {", ".join(r["tags"]) or "no tags"}, {r["edition"] or "edition unknown"}, {r["mod_version"]}): report/{r["number"]}.html\n' for r in rows), encoding="utf-8")
    for r in rows:
        (out / "report" / f'{r["number"]}.html').write_text(page(r), encoding="utf-8")
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--repo", default="owner/stnh-reports")
    a.add_argument("--sample")
    a.add_argument("--out", default="site")
    a = a.parse_args()
    data = json.loads(Path(a.sample).read_text(encoding="utf-8")) if a.sample else fetch(a.repo, os.environ.get("GITHUB_TOKEN", ""), notes=True)
    print(len(build(data, a.repo, Path(a.out))), "reports")

"""Builds the overview page from the issues of this repository. Python standard library only."""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import urllib.request
from pathlib import Path

STATUS = ("open", "needs info", "confirmed", "accepted", "fixed", "rejected", "duplicate")
WAITING = STATUS[:4]                                         # not decided yet, a closed issue cannot have one of these
EDITION = ("release", "beta")
ALIAS = {"events / code": "events", "ships / graphics": "ships"}
IMAGE = re.compile(r'!\[[^\]]*\]\((https://[^)\s]+)\)|<img[^>]*?src="(https://[^"]+)"[^>]*>')
LINK = re.compile(r"\[([^\]\n]+)\]\((https://github\.com/(?:user-attachments/files/|[\w.\-]+/[\w.\-]+/(?:blob|files)/)[\w./%\-]+)\)")
DATE = re.compile(r"\d{4}-\d\d-\d\d\Z")
DISCORD = re.compile(r"https://discord\.com/channels/[\d/]+\Z")
SAFE_IMAGE = re.compile(r"https://(?:github\.com/user-attachments/|user-images\.githubusercontent\.com/|raw\.githubusercontent\.com/)[\w./%\-?=&]+\Z")


def fetch(repo: str, token: str) -> list[dict]:
    out, page = [], 1
    while True:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/issues?state=all&per_page=100&page={page}",
                                     headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})})
        with urllib.request.urlopen(req, timeout=60) as r:
            got = json.load(r)
        out += [i for i in got if "pull_request" not in i]
        if len(got) < 100:
            return out
        page += 1


def sections(body: str) -> dict[str, str]:
    """GitHub writes a form as '### Label' followed by the answer."""
    parts = re.split(r"^### +(.+?)\s*$", re.sub(r"<!--.*?-->", "", (body or "").replace("\r\n", "\n"), flags=re.S), flags=re.M)
    out = {k.strip().lower(): v.strip() for k, v in zip(parts[1::2], parts[2::2])}
    if parts[0].strip():
        out.setdefault("summary", parts[0].strip())
    return {k: v for k, v in out.items() if v and v != "_No response_"}


def label(issue: dict, kind: str) -> str:
    return next((x["name"].split(":", 1)[1].strip() for x in issue.get("labels", []) if x["name"].startswith(kind + ":")), "")


def report(issue: dict) -> dict:
    s = sections(issue.get("body") or "")
    status = label(issue, "status")
    status = "rejected" if status == "intended" else status
    if status not in STATUS or status in WAITING and issue["state"] == "closed":
        status = ("rejected" if issue.get("state_reason") == "not_planned" else "fixed") if issue["state"] == "closed" else "open"
    login = (issue.get("user") or {}).get("login", "")
    bot = login == "github-actions[bot]"                     # only imported reports may name another reporter
    area = s.get("area", "").lower()
    edition = (label(issue, "edition") or s.get("edition", "")).lower()
    return {"number": issue["number"], "title": issue["title"].removeprefix("[Bug]").strip(), "status": status,
            "area": label(issue, "area") or ALIAS.get(area, area) or "other", "edition": edition if edition in EDITION else "", "mod_version": s.get("mod version", ""),
            "reporter": s["reported by"][:60] if bot and s.get("reported by") else login, "created": s["reported on"] if bot and DATE.match(s.get("reported on", "")) else issue["created_at"][:10], "updated": issue["updated_at"][:10],
            "comments": issue.get("comments", 0), "url": issue["html_url"],
            "discord": s.get("discord", "") if DISCORD.match(s.get("discord", "")) else "",
            **{k: s.get(n, "") for k, n in (("summary", "summary"), ("problem", "problem"), ("cause", "cause"), ("fix", "suggested fix"), ("images", "screenshots"))},
            "files": [{"name": m[1], "url": m[2]} for m in LINK.finditer(s.get("attachments", ""))]}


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
.open{border-color:#d73a4a}.needs-info{border-color:#a371f7}.confirmed{border-color:#c99700}.accepted{border-color:#2f81f7}.fixed{border-color:#1a9c3a}.rejected,.duplicate{border-color:#7a828b}section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}
h2{font-size:1.05rem;margin:0 0 6px}.text{white-space:pre-wrap;overflow-wrap:anywhere}code{background:var(--bg);padding:1px 4px;border-radius:4px}pre{background:var(--bg);padding:10px;border-radius:6px;overflow-x:auto;font-size:.88rem}img{max-width:100%;border-radius:6px;margin-top:8px}[hidden]{display:none!important}"""
MARK = {"open": "● open", "needs info": "? needs info", "confirmed": "! confirmed", "accepted": "→ accepted", "fixed": "✓ fixed", "rejected": "✗ rejected", "duplicate": "= duplicate"}


def shell(title: str, body: str, css: str) -> str:
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>'
            f'<link rel="stylesheet" href="{css}"></head><body><main>{body}</main></body></html>')


def tags(r: dict) -> str:
    return (f'<span class="tag {r["status"].replace(" ", "-")}">{MARK[r["status"]]}</span><span class="tag">{html.escape(r["area"])}</span><span class="tag">{r["edition"] or "edition unknown"}</span>'
            f'<span class="mut">#{r["number"]} · {html.escape(r["mod_version"] or "version unknown")} · {html.escape(r["reporter"])} · {r["created"]}</span>')


def index(rows: list[dict], repo: str) -> str:
    esc = lambda s: html.escape(s, quote=True)
    choice = lambda name, values: f'<select id="{name}" aria-label="{name}"><option value="">All: {name}</option>' + "".join(f'<option>{esc(v)}</option>' for v in values) + "</select>"
    uniq = lambda k: sorted({r[k] for r in rows if r[k]})
    items = "".join(f'<a class="item" href="report/{r["number"]}.html" data-status="{r["status"]}" data-area="{esc(r["area"])}" data-edition="{r["edition"]}" data-version="{esc(r["mod_version"])}" data-reporter="{esc(r["reporter"])}" '
                    f'data-find="{esc(" ".join((r["title"], r["summary"], r["cause"], str(r["number"]))).lower())}"><b>{esc(r["title"])}</b><br>{tags(r)}</a>' for r in rows)
    return shell("STNH Reports", f'''<h1>STNH Reports</h1><p class="mut">Bug reports for Star Trek New Horizons. <a href="https://github.com/{esc(repo)}/issues/new/choose">Report a bug</a> · <a href="https://github.com/{esc(repo)}/blob/main/HOWTO.md">How to report</a></p>
<div class="bar"><input id="find" type="search" placeholder="Words from title, event ID, key …" aria-label="Search">{choice("status", STATUS)}{choice("area", uniq("area"))}{choice("edition", EDITION)}{choice("version", uniq("mod_version"))}{choice("reporter", uniq("reporter"))}</div>
<p class="mut" id="count" aria-live="polite">{len(rows)} reports</p><div id="list">{items}</div>
<script>const q=i=>document.getElementById(i),S=["status","area","edition","version","reporter"];function f(){{const w=q("find").value.toLowerCase().split(/\\s+/).filter(Boolean);let n=0;
for(const e of document.querySelectorAll(".item")){{const ok=w.every(x=>e.dataset.find.includes(x))&&S.every(s=>!q(s).value||e.dataset[s]===q(s).value);e.hidden=!ok;n+=ok}}q("count").textContent=n+" reports"}}
for(const i of ["find",...S])q(i).addEventListener("input",f);f()</script>''', "style.css")


def page(r: dict) -> str:
    discord = f' · <a href="{html.escape(r["discord"], quote=True)}">Discord</a>' if r["discord"] else ""
    body = "".join(f"<section><h2>{h}</h2>{t}</section>" for h, k in (("Summary", "summary"), ("Problem", "problem"), ("Cause", "cause"), ("Suggested fix", "fix"), ("Screenshots", "images")) if (t := text(r[k])))
    if r["files"]:
        body += "<section><h2>Attachments</h2>" + "<br>".join(f'<a href="{html.escape(f["url"], quote=True)}">{html.escape(f["name"])}</a>' for f in r["files"]) + "</section>"
    return shell(f'#{r["number"]} {r["title"]}', f'<p><a href="../index.html">← All reports</a></p><h1>{html.escape(r["title"])}</h1><p>{tags(r)}</p>{body}'
                 f'<p><a href="{html.escape(r["url"], quote=True)}">Open on GitHub</a> <span class="mut">({r["comments"]} comments)</span>{discord}</p>', "../style.css")


def build(issues: list[dict], repo: str, out: Path) -> list[dict]:
    rows = sorted((report(i) for i in issues), key=lambda r: -r["number"])
    (out / "report").mkdir(parents=True, exist_ok=True)
    (out / "style.css").write_text(CSS, encoding="utf-8")
    (out / "index.html").write_text(index(rows, repo), encoding="utf-8")
    (out / "index.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "llms.txt").write_text("# STNH Reports\n\nBug reports for Star Trek New Horizons, written by testers. Full data: index.json\n\n"
                                  + "".join(f'- #{r["number"]} [{r["status"]}] {" ".join(r["title"].split())} ({r["area"]}, {r["edition"] or "edition unknown"}, {r["mod_version"]}): report/{r["number"]}.html\n' for r in rows), encoding="utf-8")
    for r in rows:
        (out / "report" / f'{r["number"]}.html').write_text(page(r), encoding="utf-8")
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--repo", default="owner/stnh-reports")
    a.add_argument("--sample")
    a.add_argument("--out", default="site")
    a = a.parse_args()
    data = json.loads(Path(a.sample).read_text(encoding="utf-8")) if a.sample else fetch(a.repo, os.environ.get("GITHUB_TOKEN", ""))
    print(len(build(data, a.repo, Path(a.out))), "reports")

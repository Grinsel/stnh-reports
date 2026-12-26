"""Test plans: a list of points from the developers, results from the testers as comments. Standard library only.

  read      points of a plan, the same text list as in the test plan of the STNH tool:
                - [ ] 1.2 Trade
                    What to do, as many lines as you like
                    Expected: what should happen
                    Wrong: what would be a bug
                    Empire: Undine
            and the results from the comments, one line each: “1.2 ok”, “1.2 bug no trade route”, “1.2 skip”
  show      the plan on the page of the report
  as_list   the plan as a text file for the STNH tool, with its (German) keywords
"""
from __future__ import annotations

import html
import re

POINT = re.compile(r"\s*[-*•]?\s*\[[ xX]\]\s*(.*)")
NUMBER = re.compile(r"((?:[A-Za-z]{1,2})?\d+(?:\.\d+)*[a-z]?)[.):]?\s+(.+)")
KEYS = {"expected": "expect", "erwartet": "expect", "richtig": "expect", "wrong": "wrong", "falsch": "wrong", "fehler": "wrong", "empire": "empire", "reich": "empire"}
KEY = re.compile(rf"({'|'.join(KEYS)})(?: wäre)?\s*:\s*(.*)", re.I)
RESULT = re.compile(r"^[ \t]*[-*]?[ \t]*\**((?:[A-Za-z]{1,2})?\d+(?:\.\d+)*[a-z]?)[.):]*\**[ \t]*[:-]?[ \t]*\**(ok|bug|skip)\b\**[ \t]*[:,.-]*[ \t]*(.*)$", re.I | re.M)
SAYS = {"ok": "✓ ok", "bug": "✗ bug", "skip": "– not testable"}


def read(text: str, comments: list[dict] = ()) -> list[dict]:
    points, now, key = [], None, "steps"
    for raw in re.sub(r"^```.*$", "", text, flags=re.M).replace("\t", "    ").splitlines():
        line = raw.strip()
        if m := POINT.fullmatch(raw):
            n = NUMBER.fullmatch(m[1].strip())
            now, key = {"no": n[1] if n else "", "title": n[2].strip() if n else m[1].strip(), "empire": "", "steps": "", "expect": "", "wrong": "", "results": []}, "steps"
            points.append(now)
        elif now and line:
            if k := KEY.fullmatch(line):
                key, line = KEYS[k[1].lower()], k[2]
            now[key] = f"{now[key]}\n{line}".strip()
            key = "steps" if key == "empire" else key
        elif not line:
            key = "steps"
    used = {p["no"].lower() for p in points}
    for n, p in enumerate(points, 1):                        # without a number nobody could answer
        while not p["no"]:
            p["no"], n = ("", n + 1) if str(n) in used else (str(n), n)
        used.add(p["no"].lower())
    by = {p["no"].lower(): p for p in points}
    for c in comments:                                       # oldest first, the last word of a person counts
        who = (c.get("user") or {}).get("login", "")
        for no, state, note in RESULT.findall((c.get("body") or "").replace("\r\n", "\n")):
            if p := by.get(no.lower()):
                p["results"] = [r for r in p["results"] if r["by"] != who] + [{"by": who, "state": state.lower(), "note": note.strip()[:300], "date": c["created_at"][:10]}]
    return points


def show(r: dict, T) -> str:
    """T: marks our own words for the translation, see build.py."""
    esc = lambda s: html.escape(s, quote=True)
    out = ""
    for p in r["points"]:
        parts = "".join(f'<p class="text">{f"<b>{T(name)}:</b> " if name else ""}{esc(p[k])}</p>' for k, name in (("empire", "Empire"), ("steps", ""), ("expect", "Expected"), ("wrong", "Wrong")) if p[k])
        results = "".join(f'<li>{SAYS[x["state"]]}: <b>{esc(x["by"])}</b> <span class="mut">{x["date"]}</span> {esc(x["note"])}</li>' for x in p["results"])
        out += f'<div class="point"><b>{esc(p["no"])} {esc(p["title"])}</b>{parts}' + (f'<ul class="short">{results}</ul>' if results else f'<p class="mut">{T("Not tested yet.")}</p>') + "</div>"
    first = esc(r["points"][0]["no"])
    return (f'<section><h2>{T("Points")}</h2>{out}</section><section><h2>{T("Send your result")}</h2><p>{T("Write a note on GitHub, one line per point:")} <code>{first} ok</code> · <code>{first} bug what happened</code> · <code>{first} skip</code>.</p>'
            f'<p><a href="{r["number"]}.txt" download="test-plan-{r["number"]}.txt">{T("Text file for the test plan in the STNH tool")}</a></p></section>')


def as_list(r: dict) -> str:
    out = [f'{r["title"]}:', ""]
    for p in r["points"]:
        out.append(f'[ ] {p["no"]} {p["title"]}')
        for k, name in (("empire", "Reich"), ("steps", ""), ("expect", "Richtig"), ("wrong", "Fehler")):
            lines = p[k].splitlines()
            out += [f"    {name + ': ' if name and not n else ''}{x}" for n, x in enumerate(lines)]
        out.append("")
    return "\n".join(out)

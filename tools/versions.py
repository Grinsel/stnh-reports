"""Keeps versions.json up to date and writes versions and tags into the forms. Standard library only.

  Everybody can write anything into a report. A version is only taken over if the report comes from the team, was imported,
  or if a developer has already looked at it. Wrong ones go into "never" in versions.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from build import ROOT, TAGS, fetch, report

FORMS = ROOT / ".github" / "ISSUE_TEMPLATE"
MOST = 10                                                    # this many per edition in the forms, versions.json keeps all
MOD = re.compile(r"[0-9a-f]{6,12}\Z")
GAME = re.compile(r"\d{1,2}\.\d{1,2}(?:\.\d{1,2})?\Z")
TEAM = ("OWNER", "MEMBER", "COLLABORATOR")
OTHER = "other"


def checked(issue: dict, r: dict) -> bool:
    return r["bot"] or issue.get("author_association") in TEAM or r["light"] in ("seen", "question", "in progress", "solved")


def learn(known: dict, issues: list[dict]) -> dict:
    """New versions go to the front, the newest report first."""
    out = {k: list(known.get(k, [])) for k in ("beta", "release", "game", "never")}
    fresh = {k: [] for k in ("beta", "release", "game")}
    for i in sorted(issues, key=lambda i: i["created_at"], reverse=True):
        r = report(i)
        if not checked(i, r):
            continue
        for kind, value, rx in ((r["edition"], r["mod_version"].lower(), MOD), ("game", r["game_version"], GAME)):
            if kind and rx.match(value) and value not in out["never"] + out[kind] + fresh[kind]:
                fresh[kind].append(value)
    for k, new in fresh.items():
        out[k] = new + out[k]
    out["game"].sort(key=lambda v: [int(x) for x in v.split(".")], reverse=True)
    return out


def options(v: dict) -> dict[str, list[str]]:
    return {"mod": [f"{x} ({e})" for e in ("beta", "release") for x in v[e][:MOST]] + [OTHER], "game": v["game"][:MOST] + [OTHER], "tags": list(TAGS)}


def fill(form: str, opts: dict[str, list[str]]) -> str:
    return re.sub(r"options: \[.*\]  # auto: (\w+)$", lambda m: f"options: {json.dumps(opts[m[1]], ensure_ascii=False)}  # auto: {m[1]}", form, flags=re.M)


def save(v: dict, path: Path = ROOT / "versions.json", forms: Path = FORMS):
    path.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(x, ensure_ascii=False)}' for k, x in v.items()) + "\n}\n", encoding="utf-8", newline="\n")
    for f in forms.glob("*.yml"):
        f.write_text(fill(f.read_text(encoding="utf-8"), options(v)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--repo", help="without: only write versions.json and labels.json into the forms")
    a = a.parse_args()
    v = json.loads((ROOT / "versions.json").read_text(encoding="utf-8"))
    save(learn(v, fetch(a.repo, os.environ.get("GITHUB_TOKEN", "")) if a.repo else []))

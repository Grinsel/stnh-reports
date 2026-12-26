"""Reminds once if a question or a request to test again gets no answer for two weeks. Runs once a day. Standard library only."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from build import REMINDER, fetch, report
from triage import call

DAYS = 14
TEXT = {"question": "The team still has a question here. Can you answer it?", "pending beta testing": "This should be fixed. Can you test it again? Please write `works now` or `still there`, with the version if you like."}


def due(issues: list[dict], now: datetime) -> list[tuple[int, str]]:
    """Number and text of every reminder that has to be sent now."""
    out, late = [], (now - timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for i in issues:
        r = report(i)
        if i["state"] != "open" or r["status"] not in TEXT or i["updated_at"] > late:
            continue
        since = max((h["at"] for h in r["history"] if h["status"] == r["status"]), default="")
        if any((c.get("body") or "").startswith(REMINDER) and c["created_at"] >= since for c in i.get("notes", [])):
            continue                                         # once is enough
        out.append((i["number"], f"{REMINDER}\n{'' if r['bot'] else '@' + i['user']['login'] + ' '}{TEXT[r['status']]}"))
    return out


if __name__ == "__main__":
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    for number, text in due(fetch(repo, token, notes=True), datetime.now(timezone.utc)):
        call("POST", f"https://api.github.com/repos/{repo}/issues/{number}/comments", token, {"body": text})
        print("#", number)

"""Writes tests/sample.json: invented test data in the shape of the GitHub interface."""
import json
from pathlib import Path


def issue(n, title, status, area, body, state="open", edition="beta"):
    return {"number": n, "title": f"[Bug] {title}", "state": state, "state_reason": None, "user": {"login": "tester"}, "labels": [{"name": f"status: {status}"}],
            "created_at": f"2026-12-{10 + n}T10:00:00Z", "updated_at": f"2026-12-{10 + n}T11:00:00Z", "comments": n, "html_url": f"https://github.com/owner/stnh-reports/issues/{n}",
            "body": f"### Edition\n\n{edition}\n\n### Mod version\n\n7e555e79\n\n### Area\n\n{area}\n\n{body}"}


rows = [
    issue(1, "Sample: fleet name is empty in STH_mia_event.5", "fixed", "localisation", "### Summary\n\nThe title shows no fleet name.\n\n### Problem\n\n1. Lose a fleet.\n2. Finish the rescue project.\n\n### Cause\n\n`TH_mia_fleet_1` instead of `STH_mia_fleet_1`.\n\n### Suggested fix\n\n_No response_", "closed"),
    issue(2, "Sample: Undine can build Borg buildings", "confirmed", "balance", "### Summary\n\nThree research labs per planet instead of one.\n\n### Problem\n\nOpen the building list as Undine.", edition="release"),
    issue(3, "Sample: <script>alert(1)</script> & \"quotes\"", "open", "events / code", "### Summary\n\n<img src=x onerror=alert(1)> stays text.\n\n### Screenshots\n\n![a](https://github.com/user-attachments/assets/abc-123)\n![b](https://evil.example/x.png)\n![c](https://github.com/user-attachments/a\"onerror=1)"),
]
Path(__file__).with_name("sample.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

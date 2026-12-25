import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))
import build  # noqa: E402
import import_reports as imp  # noqa: E402


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.rows = build.build(json.loads((HERE / "sample.json").read_text(encoding="utf-8")), "owner/stnh-reports", cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_fields(self):
        self.assertEqual([(r["number"], r["status"], r["area"]) for r in self.rows], [(3, "open", "events"), (2, "confirmed", "balance"), (1, "fixed", "localisation")])
        self.assertEqual(self.rows[2]["fix"], "")
        self.assertEqual([r["edition"] for r in self.rows], ["beta", "release", "beta"])

    def test_user_text_is_never_html(self):
        for f in ("index.html", "report/3.html"):
            page = (self.out / f).read_text(encoding="utf-8")
            self.assertNotIn("<script>alert", page)
            self.assertNotIn("<img src=x", page)
            self.assertNotIn("evil.example", page)

    def test_image_from_github(self):
        self.assertEqual((self.out / "report/3.html").read_text(encoding="utf-8").count("<img "), 1)

    def test_closed_is_not_open(self):
        i = {"number": 9, "title": "x", "state": "closed", "state_reason": "not_planned", "created_at": "2026-01-01T", "updated_at": "2026-01-01T", "html_url": "https://github.com/a/b", "body": None}
        self.assertEqual(build.report(i)["status"], "rejected")
        self.assertEqual(build.report(i | {"labels": [{"name": "status: accepted"}], "state_reason": "completed"})["status"], "fixed")
        self.assertEqual(build.report(i | {"labels": [{"name": "status: duplicate"}]})["status"], "duplicate")
        self.assertEqual(build.report(i | {"state": "open", "labels": [{"name": "status: needs info"}]})["status"], "needs info")


class Import(unittest.TestCase):
    ROWS = [{"id": f"r{n}", "title": f"T{n}", "edition": "beta", "mod_version": "7e555e79", "area": "events", "status": "open", "summary": "S", "problem": "P", "cause": "", "fix": "```\na <b>\n```",
             "reporter": "Spock", "date": "2026-12-24", "discord": "https://discord.com/channels/1/2", "files": ["files/x/list.csv"]} for n in range(3)]

    def test_one_then_the_rest_and_never_twice(self):
        made = []
        there = lambda: made
        self.assertEqual(imp.run(self.ROWS, 1, "a/b", there, made.append), ["r0"])
        self.assertEqual(imp.run(self.ROWS, 0, "a/b", there, made.append), ["r1", "r2"])
        self.assertEqual(imp.run(self.ROWS, 0, "a/b", there, made.append), [])

    def test_imported_report_reads_back(self):
        i = {"number": 1, "title": "[Bug] T", "state": "open", "created_at": "2026-12-25T1", "updated_at": "2026-12-25T1", "html_url": "https://github.com/a/b", "labels": [{"name": "status: open"}, {"name": "area: events"}]}
        r = build.report(i | {"body": imp.body(self.ROWS[0], "a/b"), "user": {"login": "github-actions[bot]"}})
        self.assertEqual((r["reporter"], r["created"], r["edition"], r["area"], r["summary"]), ("Spock", "2026-12-24", "beta", "events", "S"))
        self.assertEqual(r["files"], [{"name": "list.csv", "url": "https://github.com/a/b/blob/main/files/x/list.csv"}])
        self.assertEqual(build.LINK.findall("[x](https://evil.example/a) [y](javascript:alert(1))"), [])
        self.assertIn("<pre>a &lt;b&gt;</pre>", build.page(r))
        self.assertEqual(build.report(i | {"body": imp.body(self.ROWS[0], "a/b"), "user": {"login": "someone"}})["reporter"], "someone")


if __name__ == "__main__":
    unittest.main()

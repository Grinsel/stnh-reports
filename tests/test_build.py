import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))
import build  # noqa: E402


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
        self.assertEqual(build.report(i)["status"], "intended")


if __name__ == "__main__":
    unittest.main()

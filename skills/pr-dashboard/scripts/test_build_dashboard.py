import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_dashboard as b  # noqa: E402

KEY = re.compile(b.DEFAULT_KEY)


class Tests(unittest.TestCase):
    def test_ci(self):
        self.assertEqual(b.ci_state([]), "none")
        self.assertEqual(b.ci_state([{"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"}]), "passing")
        self.assertEqual(b.ci_state([{"__typename": "CheckRun", "status": "IN_PROGRESS"}]), "running")
        self.assertEqual(b.ci_state([{"__typename": "CheckRun", "status": "IN_PROGRESS"},
                                     {"__typename": "StatusContext", "state": "ERROR"}]), "failing")

    def test_row(self):
        pr = {"number": 7, "title": "SHOP-1 SHOP-1 fix", "url": "u", "author": {"login": "ann"},
              "isDraft": False, "reviewDecision": "REVIEW_REQUIRED", "headRefName": "x",
              "reviewRequests": [{"login": "Me"}, {"name": "team"}],
              "latestReviews": [{"state": "APPROVED"}, {"state": "COMMENTED"}], "statusCheckRollup": []}
        r = b.to_row("o/r", pr, "me", KEY, (2, False))
        self.assertEqual((r["storyKeys"], r["approvals"], r["mine"], r["reviewStatus"]), (["SHOP-1"], 1, True, "needs_review"))
        draft = b.to_row("o/r", {**pr, "isDraft": True, "title": "no key", "headRefName": "feat/SHOP-9"}, "me", KEY, (2, True))
        self.assertEqual((draft["storyKeys"], draft["mine"], draft["reviewStatus"]), (["SHOP-9"], False, "draft"))

    def test_render_escapes_script_close(self):
        out = Path(tempfile.mkdtemp()) / "d.html"
        b.render({"prs": [{"title": "</script><img src=x>"}]}, out)
        html = out.read_text()
        self.assertNotIn("</script><img", html)
        self.assertNotIn("__DATA__", html)


if __name__ == "__main__":
    unittest.main()

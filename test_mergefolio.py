from unittest import TestCase
from unittest.mock import patch
import json
import mergefolio as m


def page(number, more):
    node = dict(repository={"nameWithOwner": "ethereum/demo"}, title="<script>alert(1)</script>",
                number=number, url=f"https://github.com/ethereum/demo/pull/{number}",
                state="MERGED", mergedAt="2026-12-12", updatedAt="2026-12-13")
    return json.dumps({"data": {"search": dict(nodes=[node], issueCount=2,
                      pageInfo=dict(hasNextPage=more, endCursor="next"))}})


class Tests(TestCase):
    @patch("subprocess.check_output", side_effect=[page(1, True), page(2, False)])
    def test_pages(self, api):
        rows = m.fetch("user", ["team/internal"])
        self.assertEqual(len(rows), 2)
        args = api.call_args.args[0]
        self.assertIn("after=next", args)
        self.assertIn("term=is:pr is:public author:user -user:user sort:updated-desc -repo:team/internal", args)
        html = m.report("user", rows, 100, {"ethereum"}, [])
        self.assertIn('data-web="1"', html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert", html)
        self.assertIn("value=\"2\"", html)

    @patch("subprocess.check_output", return_value=page(1, False))
    def test_incomplete(self, api):
        with self.assertRaises(ValueError):
            m.fetch("user", [])

    def test_empty(self):
        self.assertIn("value=\"0\"", m.report("user", [], 100, set(), []))

    def test_goal_and_navigation(self):
        pr = dict(repo="ethereum/demo", title="Example", number=1, state="MERGED",
                  mergedAt="2026-12-12", url="https://github.com/ethereum/demo/pull/1")
        html = m.report("user", [pr], 2, {"ethereum"}, [], demo=True)
        self.assertIn("<strong>50%</strong>", html)
        self.assertIn('href="./slots.html"', html)
        self.assertNotIn("@@", html)
        self.assertNotIn('href="./slots.html"', m.report("user", [], 100, set(), []))

    def test_portfolio(self):
        url = 'href="https://rahmateka.my.id/"'
        self.assertIn(url, m.report("rhmatzeka", [], 100, set(), []))
        self.assertNotIn(url, m.report("user", [], 100, set(), [], demo=True))

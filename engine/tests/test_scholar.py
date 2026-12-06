"""The scholarly-services client: caching, pacing, retries, refusals, the budget.

    py -m unittest discover -s engine/tests
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litfake import FakeNet  # noqa: E402

import scholar  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 100.0
        self.slept = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 2))
        self.t += s


def client(net, tmp=None, **kw):
    clock = Clock()
    c = scholar.Client(Path(tmp) / "scholar" if tmp else None, urlopen=net, sleep=clock.sleep, clock=clock, **kw)
    return c, clock


class Client(unittest.TestCase):
    def test_cache_answers_once(self):
        net = FakeNet()
        with tempfile.TemporaryDirectory() as d:
            c, _ = client(net, d)
            a = c.crossref_work("10.14722/ndss.2018.23204")
            b = c.crossref_work("10.14722/ndss.2018.23204")
            self.assertEqual(a, b)
            self.assertEqual(len(net.calls), 1)
            cached = list((Path(d) / "scholar" / "crossref").glob("*.json"))
            self.assertEqual(len(cached), 1)
            self.assertIn("fetched", json.loads(cached[0].read_text(encoding="utf-8")))
            off, _ = client(FakeNet(), d, offline=True)
            self.assertEqual(off.crossref_work("10.14722/ndss.2018.23204"), a)
            with self.assertRaises(scholar.ServiceError):
                off.crossref_work("10.1109/mprv.2018.03367731")

    def test_user_agent_has_no_personal_data(self):
        net = FakeNet()
        c, _ = client(net)
        seen = {}

        def spy(req, timeout=None):
            seen.update(req.headers)
            return net(req, timeout)
        c._urlopen = spy
        c.crossref_work("10.14722/ndss.2018.23204")
        ua = seen["User-agent"]
        self.assertTrue(ua.startswith("agentic-thesis-kit/"))
        self.assertNotIn("@", ua)
        self.assertNotIn("mailto", " ".join(net.calls))

    def test_api_key_is_sent_but_never_cached(self):
        net = FakeNet()
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"OPENALEX_API_KEY": "k-123"}):
            c, _ = client(net, d)
            c.openalex_work("doi:10.14722/ndss.2018.23204")
            self.assertIn("api_key=k-123", net.calls[-1])
            for f in (Path(d) / "scholar").rglob("*.json"):
                self.assertNotIn("k-123", f.read_text(encoding="utf-8"))

    def test_pace(self):
        c, clock = client(FakeNet())
        c.arxiv_atom(["1805.03409"])
        c.arxiv_atom(["1706.03762"])
        self.assertEqual(clock.slept, [3.1])

    def test_retry_on_busy(self):
        n = {"i": 0}
        net = FakeNet()

        def flaky(req, timeout=None):
            n["i"] += 1
            if n["i"] == 1:
                from litfake import http_error
                raise http_error(req.full_url, 503, {"Retry-After": "2"})
            return net(req, timeout)
        c, clock = client(flaky)
        c.crossref_work("10.14722/ndss.2018.23204")
        self.assertEqual(n["i"], 2)
        self.assertIn(2.0, clock.slept)

    def test_not_found_and_refused(self):
        c, _ = client(FakeNet({r"crossref.*10\.403/": (403, b"", {})}))
        with self.assertRaises(scholar.NotFound):
            c.crossref_work("10.0000/nothing")
        with self.assertRaises(scholar.Blocked):
            c.crossref_work("10.403/refused")

    def test_budget(self):
        c, _ = client(FakeNet(budget="0.0420"))
        self.assertIn("not known", c.budget_line())
        c.openalex_work("doi:10.14722/ndss.2018.23204")
        self.assertAlmostEqual(c.openalex_left, 0.042)
        self.assertIn("about 42 searches", c.budget_line())

    def test_budget_exhausted(self):
        net = FakeNet({r"openalex.*search=": (429, b"", {"X-RateLimit-Remaining-USD": "0"})})
        c, _ = client(net)
        with self.assertRaises(scholar.BudgetExhausted):
            c.openalex_search("iot")

    def test_download_keeps_only_pdfs(self):
        pdf = b"%PDF-1.7\n...%%EOF"
        net = FakeNet({r"good\.pdf": (200, pdf, {"Content-Type": "application/pdf"}),
                       r"page\.pdf": (200, b"<html>robot check</html>", {"Content-Type": "text/html"}),
                       r"denied\.pdf": (403, b"", {})})
        with tempfile.TemporaryDirectory() as d:
            c, _ = client(net)
            dest = Path(d) / "a" / "x.pdf"
            c.download_pdf("https://example.org/good.pdf", dest)
            self.assertEqual(dest.read_bytes(), pdf)
            with self.assertRaises(scholar.Blocked) as e:
                c.download_pdf("https://example.org/page.pdf", Path(d) / "y.pdf")
            self.assertIn("text/html", str(e.exception))
            with self.assertRaises(scholar.Blocked):
                c.download_pdf("https://example.org/denied.pdf", Path(d) / "z.pdf")
            self.assertFalse((Path(d) / "y.pdf").exists())
            self.assertEqual(list(Path(d).rglob("*.part")), [])


if __name__ == "__main__":
    unittest.main()

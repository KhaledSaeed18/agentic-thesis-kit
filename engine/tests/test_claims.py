"""The claim check: numbers, draft units, notes and the gap list.

    py -m unittest discover -s engine/tests
"""
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import claims  # noqa: E402
import papers  # noqa: E402

DEMO = Path(__file__).resolve().parents[2] / "examples" / "demo-thesis"


def values(text, **kw):
    return [str(n.value) for n in claims.numbers(text, **kw)]


class Numbers(unittest.TestCase):
    def test_digits(self):
        self.assertEqual(values("about 1,000 packets and 5,400 with 35 autoencoders"), ["1000", "5400", "35"])
        self.assertEqual(values("a mean FPR of 0.007 and 174 ms"), ["0.007", "174"])
        self.assertEqual(values("from 200,000–300,000 infections"), ["200000", "300000"])
        self.assertEqual(values("TPR of 100% and 99.9 %"), ["100", "99.9"])

    def test_names_are_not_numbers(self):
        self.assertEqual(values("CICIoT2023 and IoT-23 on a Raspberry Pi 3B with 5G and 802.11.3"), [])
        self.assertEqual(values("the 26th USENIX Security Symposium"), [])
        self.assertEqual(values("version 1.0.0"), [])

    def test_spelled(self):
        self.assertEqual(values("nine devices, two botnets, thirty-five models, one of them"), ["9", "2", "35"])
        self.assertEqual(values("nine devices", spelled=False), [])

    def test_sources_may_attach_units(self):
        self.assertEqual(values("took 174ms", attached_ok=True), ["174"])
        self.assertEqual(values("took 174ms"), [])

    def test_rounding(self):
        idx = claims.value_index("a rate of 99.93 and 0.0071")
        n = claims.numbers("99.9")[0]
        self.assertEqual(claims.lookup(n, idx), ([10], "99.93"))
        self.assertEqual(claims.lookup(claims.numbers("0.007")[0], idx)[1], "0.0071")
        self.assertEqual(claims.lookup(claims.numbers("99")[0], idx), ([], ""))   # an integer does not round

    def test_equal_values(self):
        idx = claims.value_index("1 000 and 0.0070")
        self.assertIn(Decimal("1E+3"), idx)
        self.assertTrue(claims.lookup(claims.numbers("1,000")[0], claims.value_index("1,000 packets"))[0])
        self.assertTrue(claims.lookup(claims.numbers("0.007")[0], idx)[0])


class Units(unittest.TestCase):
    DRAFT = """# Chapter 1: Introduction

<!--
A comment with 12345 [@nobody].
-->

Mirai peaked at about 600,000 infections [@antonakakis2017mirai]. It used a dictionary attack, e.g. on
Telnet. Section [XREF: 1.2] says more; the work asks three questions.

## 1.1 Datasets

- A list item with 33 attacks [@neto2023ciciot2023].

[TABLE 1-1: caption=Datasets [@garcia2020iot23] | widths=50,50]
| Dataset | Captures |
|---|---|
| IoT-23 [@garcia2020iot23] | 20 malware and 3 benign |
[/TABLE]

Our own detector ran 42 tests.

## Notes

- 999 is after the end [@antonakakis2017mirai].
"""

    def test_units(self):
        units = claims.draft_units(self.DRAFT)
        texts = [(u.kind, u.keys) for u in units]
        self.assertEqual(texts, [
            ("sentence", ["antonakakis2017mirai"]),
            ("sentence", []),                  # "It used ... e.g. on Telnet." stays one sentence
            ("sentence", []),
            ("sentence", ["neto2023ciciot2023"]),
            ("caption", ["garcia2020iot23"]),
            ("row", []),
            ("row", ["garcia2020iot23"]),
            ("sentence", []),
        ])
        self.assertTrue(units[1].text.endswith("Telnet."))

    def test_check_draft(self):
        with tempfile.TemporaryDirectory() as d:
            texts, notes = Path(d) / "t", Path(d) / "n"
            texts.mkdir()
            notes.mkdir()
            (texts / "antonakakis2017mirai.txt").write_text("page one\fa peak of 600,000 infections\f", "utf-8")
            (notes / "neto2023ciciot2023.md").write_text(
                "| ID | Fact | Where |\n|---|---|---|\n| C1 | 33 attacks in 105 devices. | Abstract |\n", "utf-8")
            src = claims.Sources(texts, notes)
            res = claims.check_draft(self.DRAFT, src)
            found = {f.num.raw: f.where for _, fs in res.checked for f in fs}
            self.assertEqual(found["600,000"], ["antonakakis2017mirai text p. 2"])
            self.assertEqual(found["33"], ["neto2023ciciot2023:C1 (Abstract)"])
            self.assertEqual([u.keys for u, _ in res.no_source], [["garcia2020iot23"]])
            self.assertEqual([[n.raw for n in ns] for _, ns in res.uncited], [["42"]])
            self.assertEqual(res.missing, [])
            report = "\n".join(claims.draft_report("ch1.md", res))
            self.assertIn("2 numbers in 2 cited sentences and rows; 2 found", report)

    def test_missing_number(self):
        with tempfile.TemporaryDirectory() as d:
            texts = Path(d)
            (texts / "antonakakis2017mirai.txt").write_text("a peak of 400,000 infections", "utf-8")
            res = claims.check_draft("Mirai peaked at 600,000 [@antonakakis2017mirai].",
                                     claims.Sources(texts, texts))
            self.assertEqual([f.num.raw for _, f in res.missing], ["600,000"])

    def test_references_to_parts_are_not_claims(self):
        # D35: "Chapters 1 to 5", "Section 4.2", "Table 3" name parts of a document.
        def kept(s):
            return [n.raw for n in claims.drop_references(s, claims.numbers(s))]
        self.assertEqual(kept("Part A writes Chapters 1 to 5 and a preliminary Chapter 6."), [])
        self.assertEqual(kept("See Section 4.2 and Table 3 of the paper, p. 12, and Sections 2, 3 and 4."), [])
        self.assertEqual(kept("It ran 33 attacks on 105 devices over 12 weeks, in Week 3."), ["33", "105", "12"])
        self.assertEqual(kept("Table 5 gives 99.57% for ten attack types"), ["99.57%", "ten"])
        draft = ("# Proposal\n\nPart A delivers Chapters 1–5 and Chapter 6 in draft.\n\n"
                 "Kitsune handled about 5,400 packets per second (Section V-E) [@mirsky2018kitsune].\n\n"
                 "## References\n\n- [@mirsky2018kitsune] Y. Mirsky et al., NDSS 2018, pp. 1–15.\n")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "mirsky2018kitsune.txt").write_text("about 5,400 packets per second", "utf-8")
            res = claims.check_draft(draft, claims.Sources(Path(d), Path(d)))
        self.assertEqual(res.uncited, [])                   # the chapter numbers are not claims
        self.assertEqual(res.missing, [])                   # the reference list is not checked
        self.assertEqual([f.num.raw for _, fs in res.checked for f in fs], ["5,400"])


class NotesAndGaps(unittest.TestCase):
    def test_demo_notes_pass(self):
        import bib
        keys = set(bib.load(DEMO / "sources" / "references.bib"))
        with tempfile.TemporaryDirectory() as d:
            problems, counts = claims.check_notes(DEMO / "notes", keys, Path(d))
        self.assertEqual(sum(counts.values()), 45)
        self.assertEqual([p for p in problems if p[0] in ("FAIL", "WARN")], [])

    def test_note_problems(self):
        with tempfile.TemporaryDirectory() as d:
            notes, texts = Path(d) / "notes", Path(d) / "texts"
            notes.mkdir()
            texts.mkdir()
            (notes / "a2020x.md").write_text(
                "# A\n\n| ID | Fact | Where |\n|---|---|---|\n| A1 | 12 cats | p. 1 |\n| A1 | 13 dogs |  |\n"
                "| | no id | p. 2 |\n", "utf-8")
            (texts / "a2020x.txt").write_text("we saw 12 cats", "utf-8")
            problems, counts = claims.check_notes(notes, {"a2020x"}, texts)
            msgs = [m for _, _, m in problems]
            self.assertIn("line 6: the ID A1 is used twice", msgs)
            self.assertIn("A1: says nowhere where the fact is in the source", msgs)
            self.assertIn("A1: 13 is not in the source's text", msgs)
            self.assertIn("line 7: a fact without an ID", msgs)

    def test_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            notes = Path(d)
            (notes / "a2020x.md").write_text("| ID | Fact | Where |\n|---|---|---|\n| A1 | x | p. 1 |\n", "utf-8")
            (notes / "gaps.md").write_text(
                "# Gaps\n\n## G1. No long runs\nEvidence: a2020x:A1.\n\n## G2. Nothing cited\nJust words.\n\n"
                "## G3. Wrong IDs\nEvidence: a2020x:A9, b2021y:B1.\n", "utf-8")
            out = claims.check_gaps(notes / "gaps.md", notes)
            self.assertEqual(out, [
                ("FAIL", "G2. Nothing cited: cites no fact (write key:ID, for example mirsky2018kitsune:K4)"),
                ("FAIL", "line 10: a2020x:A9: the note has no fact A9"),
                ("FAIL", "line 10: b2021y:B1: there is no note notes/b2021y.md"),
            ])


class PaperText(unittest.TestCase):
    def test_page_of(self):
        t = "one\ftwo\fthree"
        self.assertEqual([papers.page_of(t, t.index(w)) for w in ("one", "two", "three")], [1, 2, 3])
        self.assertIsNone(papers.page_of("no pages", 3))

    def test_jats(self):
        xml = """<article><front><article-meta><title-group><article-title>A Title</article-title></title-group>
        <abstract><p>The abstract.</p></abstract></article-meta></front><body>
        <sec><title>Introduction</title><p>We ran 33 attacks.</p>
        <sec><title>Setup</title><p>On 105 devices.</p>
        <table-wrap><caption><p>Table 1. Devices</p></caption><table><tr><th>Kind</th><th>N</th></tr>
        <tr><td>Camera</td><td>12</td></tr></table></table-wrap></sec></sec>
        </body><back><ref-list><ref>Not this.</ref></ref-list></back></article>"""
        t = papers.jats_text(xml)
        self.assertIn("A Title\nAbstract\nThe abstract.\n## Introduction\nWe ran 33 attacks.\n### Setup", t)
        self.assertIn("Camera | 12", t)
        self.assertNotIn("Not this", t)

    def test_ids_in_text(self):
        t = ("A Paper\nDOI: 10.1109/MPRV.2018.03367731.\narXiv:1805.03409v1 [cs.CR]\fpage two 10.1234/zzz\f"
             "page three 10.2345/yyy")
        self.assertEqual(papers.ids_in_text(t), [("doi", "10.1109/mprv.2018.03367731"), ("doi", "10.1234/zzz"),
                                                 ("arxiv", "1805.03409")])

    def test_pdf_text_pages(self):
        from litfake import tiny_pdf
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.pdf"
            if not tiny_pdf(p, ["first page 600,000", "second page"]):
                self.skipTest("PyMuPDF is not installed")
            t = papers.pdf_text(p)
            self.assertEqual(t.count("\f"), 1)
            self.assertEqual(papers.page_of(t, t.index("600,000")), 1)
            self.assertEqual(papers.page_of(t, t.index("second")), 2)

    def test_ligatures(self):
        self.assertEqual("eﬃcient ﬁle".translate(papers.LIGATURES), "efficient file")

    def test_a_form_feed_inside_a_page_is_not_a_page_break(self):
        # Some PDFs' figures extract as control characters, form feeds among them
        # (the Mirai paper's do): they must not split a page, or every later page
        # number is off.
        import types
        from unittest import mock

        class Page:
            def __init__(self, text):
                self.text = text

            def get_text(self, kind):
                return self.text

        class Doc(list):
            needs_pass = False

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        fake = types.SimpleNamespace(
            open=lambda path: Doc([Page("one\x0c\x01figure ﬁt\n"), Page("two 600,000\x0c")]),
            TOOLS=types.SimpleNamespace(mupdf_display_errors=lambda on: None))
        with mock.patch.dict(sys.modules, {"pymupdf": fake}):
            t = papers.pdf_text(Path("x.pdf"))
        self.assertEqual(t.split("\f"), ["one  figure fit\n", "two 600,000 "])
        self.assertEqual(papers.page_of(t, t.index("600,000")), 2)


if __name__ == "__main__":
    unittest.main()

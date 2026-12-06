"""The literature commands (lit.py) in a scratch workspace, on recorded answers.

    py -m unittest discover -s engine/tests
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litfake import ENGINE, FakeNet, fixture, tiny_pdf  # noqa: E402

import bib  # noqa: E402
import catalogue  # noqa: E402
import lit  # noqa: E402
import scholar  # noqa: E402

DEMO = ENGINE.parent / "examples" / "demo-thesis"
BIB_HEAD = "% The thesis bibliography.\n"
JATS = (b"<article><front><article-meta><title-group><article-title>CICIoT2023</article-title></title-group>"
        b"</article-meta></front><body><sec><title>Results</title><p>33 attacks on 105 devices.</p></sec>"
        b"</body></article>")


def pdf_bytes(pages):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.pdf"
        if not tiny_pdf(p, pages):
            return None
        return p.read_bytes()


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "thesis.yaml").write_text("pack: liu-mcce\ntemplate: cce-2025-2026\n", encoding="utf-8")
        (self.root / "sources").mkdir()
        (self.root / "notes").mkdir()
        (self.root / "sources" / "references.bib").write_text(BIB_HEAD, encoding="utf-8")
        self.lines = []
        self.net = FakeNet()
        self.lit = self.make()

    def make(self, net=None):
        root, paths = lit.workspace_paths(self.root)
        client = scholar.Client(paths["cache"] / "scholar", urlopen=net or self.net, sleep=lambda s: None)
        return lit.Lit(root, paths, client, out=self.lines.append)

    def tearDown(self):
        self.tmp.cleanup()

    def out(self):
        return "\n".join(self.lines)

    def bib(self):
        return bib.load(self.root / "sources" / "references.bib")

    def cat(self):
        return {r["key"]: r for r in catalogue.Catalogue(self.root / "sources" / "catalogue.csv").rows}


class Add(Workspace):
    def test_add_writes_checked_entries_and_rows(self):
        rc = self.lit.add(["10.14722/ndss.2018.23204", "https://doi.org/10.1109/MPRV.2018.03367731",
                           "10.5281/zenodo.4743746"], subject="Detection", why="core method")
        self.assertEqual(rc, 0, self.out())
        entries = self.bib()
        self.assertEqual(set(entries), {"mirsky2018kitsune", "meidan2018nbaiot", "garcia2020iot23"})
        self.assertEqual(entries["mirsky2018kitsune"]["type"], "inproceedings")
        self.assertEqual(entries["garcia2020iot23"]["type"], "dataset")
        rows = self.cat()
        k = rows["mirsky2018kitsune"]
        self.assertEqual((k["status"], k["subject"], k["why"], k["arxiv"]), ("included", "detection", "core method",
                                                                              "1802.09089"))
        self.assertTrue(k["checked"].endswith("Crossref + OpenAlex"))
        self.assertTrue(rows["garcia2020iot23"]["checked"].endswith("DataCite"))
        self.assertTrue((self.root / "sources" / "catalogue.csv").read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_preprint_becomes_its_published_version(self):
        self.lit.add(["arXiv:1805.03409"], subject="detection")
        self.assertIn("published as DOI 10.1109/mprv.2018.03367731", self.out())
        e = self.bib()["meidan2018nbaiot"]
        self.assertEqual((e["type"], e["journal"]), ("article", "IEEE Pervasive Computing"))
        self.assertEqual(self.cat()["meidan2018nbaiot"]["arxiv"], "1805.03409")

    def test_duplicates_are_not_added_twice(self):
        self.lit.add(["10.14722/ndss.2018.23204"])
        self.lit.add(["arXiv:1802.09089", "doi:10.14722/NDSS.2018.23204"])
        self.assertEqual(list(self.bib()), ["mirsky2018kitsune"])
        rows = self.cat()
        self.assertEqual(list(rows), ["mirsky2018kitsune"])
        self.assertEqual(rows["mirsky2018kitsune"]["kind"], "conference")     # the preprint did not overwrite it
        self.assertIn("already in the bib as mirsky2018kitsune", self.out())

    def test_candidate_then_included(self):
        self.lit.add(["10.3390/s23135941"], candidate=True, why="large recent dataset")
        self.assertEqual(self.bib(), {})
        self.assertEqual(self.cat()["neto2023ciciot2023"]["status"], "candidate")
        self.lit.add(["neto2023ciciot2023"], subject="datasets")
        self.assertIn("neto2023ciciot2023", self.bib())
        row = self.cat()["neto2023ciciot2023"]
        self.assertEqual((row["status"], row["subject"], row["pmcid"]), ("included", "datasets", "PMC10346235"))

    def test_retracted_is_excluded(self):
        w = json.loads(fixture("oa_work_ciciot.json"))
        w["is_retracted"] = True
        lt = self.make(FakeNet({r"openalex\.org/works/doi:10\.3390": (200, json.dumps(w).encode(), {})}))
        self.assertEqual(lt.add(["10.3390/s23135941"]), 1)
        self.assertEqual(self.bib(), {})
        row = self.cat()["neto2023ciciot2023"]
        self.assertEqual(row["status"], "excluded")
        self.assertTrue(row["why"].startswith("RETRACTED"))

    def test_openalex_only_work_asks_for_a_check(self):
        mirai = json.loads(fixture("oa_title_mirai.json"))["results"][0]
        lt = self.make(FakeNet({r"openalex\.org/works/W2748868501": (200, json.dumps(mirai).encode(), {})}))
        self.assertEqual(lt.add(["W2748868501"], subject="background"), 1)
        e = self.bib()["antonakakis2017understanding"]
        self.assertEqual((e["type"], e["pages"]), ("inproceedings", "1093--1110"))
        self.assertIn("no registry holds this work (no DOI)", self.out())

    def test_unknown_identifiers(self):
        self.assertEqual(self.lit.add(["10.0000/nothing", "not an id"]), 1)
        self.assertIn("doi.org does not know the DOI 10.0000/nothing", self.out())
        self.assertIn("not a DOI, arXiv ID", self.out())
        self.assertEqual(self.bib(), {})

    def test_exclude(self):
        self.lit.add(["10.14722/ndss.2018.23204"])
        self.assertEqual(self.lit.exclude(["mirsky2018kitsune", "10.3390/s23135941"], why="out of scope"), 0)
        rows = self.cat()
        self.assertEqual({k: r["status"] for k, r in rows.items()},
                         {"mirsky2018kitsune": "excluded", "neto2023ciciot2023": "excluded"})
        self.assertIn("it stays in the bib", self.out())
        with self.assertRaises(ValueError):
            self.lit.exclude(["x"], why="")


class Search(Workspace):
    def test_search_lists_marks_and_logs(self):
        results = {"meta": {"count": 1234}, "results": [json.loads(fixture("oa_work_kitsune.json")),
                                                         json.loads(fixture("oa_work_ciciot.json"))]}
        answer = (200, json.dumps(results).encode(), {"X-RateLimit-Remaining-USD": "0.0990",
                                                      "X-RateLimit-Cost-USD": "0.001"})
        lt = self.make(FakeNet({r"works\?search=": answer}))
        lt.add(["10.14722/ndss.2018.23204"])
        self.lines.clear()
        lt.search("iot intrusion | autoencoder", years="2018-2026", oa=True, n=2, where="all")
        out = self.out()
        self.assertIn("OpenAlex: 1234 works match “iot intrusion | autoencoder” in their titles, abstracts or "
                      "full texts", out)
        self.assertIn("[included: mirsky2018kitsune] 2018 Mirsky et al.: Kitsune", out)
        self.assertIn("about 99 searches", out)
        log = (self.root / "sources" / "searches.md").read_text(encoding="utf-8")
        self.assertIn("| iot intrusion \\| autoencoder | publication_year=2018-2026, is_oa=true | 2 | 1234 |", log)
        with self.assertRaises(ValueError):
            lt.search("x", years="recent")
        with self.assertRaises(ValueError):
            lt.search("x", where="everywhere")

    def test_sorted_search_looks_in_titles_and_abstracts(self):
        """D36: sorted by citations, a full-text match lists famous works that only mention the words."""
        results = {"meta": {"count": 77}, "results": [json.loads(fixture("oa_work_kitsune.json"))]}
        net = FakeNet({r"title_and_abstract\.search": (200, json.dumps(results).encode(), {})})
        lt = self.make(net)
        lt.search("iot intrusion, gateway", years="2022-2026", n=10, sort="cited")
        url = next(u for u in net.calls if "api.openalex.org/works?" in u)
        self.assertNotIn("search=", url.split("filter=")[0])
        self.assertIn("filter=title_and_abstract.search:iot+intrusion+gateway,publication_year:2022-2026", url)
        self.assertIn("sort=cited_by_count:desc", url)
        self.assertIn("in their titles or abstracts", self.out())
        log = (self.root / "sources" / "searches.md").read_text(encoding="utf-8")
        self.assertIn("| iot intrusion, gateway | in=abstracts, publication_year=2022-2026, sort=cited | 1 | 77 |", log)
        self.lines.clear()
        lt.search("iot intrusion", n=10, sort="recent", where="titles")
        self.assertIn("filter=title.search:iot+intrusion&sort=publication_date:desc", net.calls[-1])
        self.assertIn("in their titles; the first", self.out())


class FetchAndText(Workspace):
    def test_fetch(self):
        pdf = pdf_bytes(["Kitsune\nabout 1,000 packets per second", "page two 5,400"])
        if pdf is None:
            self.skipTest("PyMuPDF is not installed")
        net = FakeNet({r"arxiv\.org/pdf/1802\.09089": (200, pdf, {"Content-Type": "application/pdf"}),
                       r"doi\.org/10\.14722/ndss": (200, b"<html>landing</html>", {"Content-Type": "text/html"}),
                       r"mdpi\.com": (403, b"", {}),
                       r"europepmc.*fullTextXML": (200, JATS, {})})
        lt = self.make(net)
        lt.add(["10.14722/ndss.2018.23204"], subject="detection")
        lt.add(["10.3390/s23135941", "10.5281/zenodo.4743746"], subject="datasets")
        self.lines.clear()
        self.assertEqual(lt.fetch(), 1, self.out())       # CICIoT2023's PDF still needs a browser
        rows = self.cat()
        self.assertEqual(rows["mirsky2018kitsune"]["pdf"], "sources/papers/detection/mirsky2018kitsune.pdf")
        text = (self.root / ".cache" / "papers_text" / "mirsky2018kitsune.txt").read_text(encoding="utf-8")
        self.assertIn("\f", text)
        self.assertEqual(rows["neto2023ciciot2023"]["pdf"], "")
        self.assertIn("33 attacks", (self.root / rows["neto2023ciciot2023"]["text"]).read_text(encoding="utf-8"))
        out = self.out()
        self.assertIn("mirsky2018kitsune (arXiv copy)", out)
        self.assertIn("text only, no PDF (page numbers unknown): neto2023ciciot2023 (Europe PMC PMC10346235)", out)
        self.assertIn("datasets, no paper to fetch (their notes quote the record): garcia2020iot23", out)
        self.assertIn("neto2023ciciot2023: https://doi.org/10.3390/s23135941", out)
        self.assertIn("tried https://www.mdpi.com/", out)
        self.assertIn("-> sources/papers/datasets/neto2023ciciot2023.pdf", out)

    def test_fetch_uses_the_students_own_copy(self):
        # A PDF named after the key, anywhere under sources/papers/ (here the flat
        # layout of a v0.1 workspace), is used where it is: no download, no move.
        own = self.root / "sources" / "papers" / "mirsky2018kitsune.pdf"
        if not tiny_pdf(own, ["Kitsune\nabout 1,000 packets per second", "page two"]):
            self.skipTest("PyMuPDF is not installed")
        net = FakeNet({r"arxiv\.org/pdf|doi\.org/10\.14722/ndss": (403, b"", {})})
        lt = self.make(net)
        lt.add(["10.14722/ndss.2018.23204"], subject="detection")
        self.lines.clear()
        self.assertEqual(lt.fetch(), 0, self.out())
        self.assertFalse([u for u in net.calls if "arxiv.org/pdf" in u])
        row = self.cat()["mirsky2018kitsune"]
        self.assertEqual(row["pdf"], "sources/papers/mirsky2018kitsune.pdf")
        self.assertIn("1,000 packets", (self.root / row["text"]).read_text(encoding="utf-8"))
        self.assertFalse((self.root / "sources" / "papers" / "detection" / "mirsky2018kitsune.pdf").exists())
        self.assertIn("already in your papers folder, not downloaded again: mirsky2018kitsune "
                      "(sources/papers/mirsky2018kitsune.pdf)", self.out())

    def test_text_refreshes_text_whose_pages_are_off(self):
        # v0.1's pdftext joined pages with a newline: such a file has no page breaks
        # and must be extracted again, even though it is newer than its PDF.
        pdf = self.root / "sources" / "papers" / "detection" / "mirsky2018kitsune.pdf"
        if not tiny_pdf(pdf, ["page one, a line of text\n" * 20, "page two 5,400, a line\n" * 20]):  # not a scan
            self.skipTest("PyMuPDF is not installed")
        old = self.root / ".cache" / "papers_text" / "mirsky2018kitsune.txt"
        old.parent.mkdir(parents=True)
        old.write_text("page one\npage two 5,400\n", encoding="utf-8")
        self.assertEqual(self.lit.text(), 0)
        self.assertIn("extracted again, because their pages did not match the PDF: mirsky2018kitsune", self.out())
        self.assertEqual(old.read_text(encoding="utf-8").count("\f"), 1)
        self.lines.clear()
        self.lit.text()
        self.assertIn("already there: 1", self.out())
        self.assertNotIn("extracted again", self.out())

    def test_read_a_page_or_a_phrase(self):
        texts = self.root / ".cache" / "papers_text"
        texts.mkdir(parents=True)
        (texts / "paged.txt").write_text("Title page\fWe saw a peak of\n600,000 infections.\fEnd 600,000", "utf-8")
        (texts / "pmc.txt").write_text("A Title\n## 3. Method\nWe ran 33 attacks.\n## 4. Results\n", "utf-8")
        self.assertEqual(self.lit.read("paged", page=2), 0)
        self.assertIn("## paged, page 2 of 3", self.out())
        self.assertIn("We saw a peak of\n600,000 infections.", self.out())
        self.lines.clear()
        self.assertEqual(self.lit.read("paged", find="peak of 600,000"), 0)   # across a line break
        self.assertIn("found 1 time (3 pages)", self.out())
        self.assertIn("  p. 2: …", self.out())
        self.lines.clear()
        self.lit.read("paged", find="600,000")
        self.assertIn("found 2 times", self.out())
        self.assertIn("  p. 3: …", self.out())
        self.lines.clear()
        self.assertEqual(self.lit.read("pmc", find="33 attacks"), 0)
        self.assertIn("  § 3. Method: …", self.out())
        self.assertIn("no page numbers", self.out())
        self.assertEqual(self.lit.read("paged", page=9), 1)
        self.assertEqual(self.lit.read("pmc", page=1), 1)
        self.assertEqual(self.lit.read("paged", find="not there"), 1)
        self.assertEqual(self.lit.read("nobody", page=1), 1)

    def test_add_files_an_imported_source_under_a_subject(self):
        src = self.root / "export.bib"
        src.write_text("@inproceedings{kitsune, title={Kitsune: An Ensemble of Autoencoders for Online Network"
                       " Intrusion Detection}, author={Mirsky, Yisroel}, year={2018},"
                       " doi={10.14722/ndss.2018.23204}}\n", encoding="utf-8")
        self.assertEqual(self.lit.import_bib(src, subject=""), 0, self.out())
        self.assertEqual(self.cat()["kitsune"]["subject"], "")
        self.assertEqual(self.lit.add(["kitsune"], subject="detection"), 0)
        row = self.cat()["kitsune"]
        self.assertEqual((row["status"], row["subject"]), ("included", "detection"))
        self.assertEqual(list(self.bib()), ["kitsune"])          # no second entry

    def test_fetch_lists_what_needs_a_browser(self):
        net = FakeNet({r"doi\.org/10\.14722/ndss": (200, b"<html>landing</html>", {"Content-Type": "text/html"}),
                       r"arxiv\.org/pdf": (403, b"", {})})
        lt = self.make(net)
        lt.add(["10.14722/ndss.2018.23204"], subject="detection")
        self.lines.clear()
        self.assertEqual(lt.fetch(), 1)
        out = self.out()
        self.assertIn("download these in a browser", out)
        self.assertIn("-> sources/papers/detection/mirsky2018kitsune.pdf", out)
        self.assertIn("not a PDF", out)

    def test_text_and_list(self):
        self.lit.add(["10.14722/ndss.2018.23204"], subject="detection")
        if not tiny_pdf(self.root / "sources" / "papers" / "detection" / "mirsky2018kitsune.pdf", ["Kitsune " * 80]):
            self.skipTest("PyMuPDF is not installed")
        tiny_pdf(self.root / "sources" / "papers" / "other" / "unnamed.pdf", ["x " * 300])
        self.lines.clear()
        self.lit.text()
        self.assertIn("text extracted: 2", self.out())
        self.assertIn("unnamed.pdf is not named after a bib key", self.out())
        self.assertEqual(self.cat()["mirsky2018kitsune"]["text"], ".cache/papers_text/mirsky2018kitsune.txt")
        self.lines.clear()
        self.lit.text()
        self.assertIn("already there: 2", self.out())
        self.lines.clear()
        self.lit.list_sources()
        self.assertIn("[needs: note]", self.out())

    def test_list_asks_no_paper_of_a_dataset(self):
        self.lit.add(["10.5281/zenodo.4743746", "10.3390/s23135941"], subject="datasets")
        self.lines.clear()
        self.lit.list_sources()
        lines = {ln.split()[2]: ln for ln in self.lines if ln.startswith("  included")}
        self.assertTrue(lines["garcia2020iot23"].endswith("[needs: note]"), lines["garcia2020iot23"])
        self.assertTrue(lines["neto2023ciciot2023"].endswith("[needs: PDF, text, note]"), lines["neto2023ciciot2023"])


class NotesAndAudit(Workspace):
    def demo(self):
        shutil.copy(DEMO / "sources" / "references.bib", self.root / "sources" / "references.bib")
        for p in (DEMO / "notes").glob("*.md"):
            shutil.copy(p, self.root / "notes" / p.name)

    def test_notes_for_several_keys(self):
        """One command for several notes: an agent need not loop in the shell (install test)."""
        self.lit.add(["10.14722/ndss.2018.23204", "10.1109/MPRV.2018.03367731"])
        self.assertEqual(self.lit.notes(["mirsky2018kitsune", "ghost2020x", "meidan2018nbaiot"]), 1)
        self.assertTrue((self.root / "notes" / "mirsky2018kitsune.md").exists())
        self.assertTrue((self.root / "notes" / "meidan2018nbaiot.md").exists())
        self.assertIn("ghost2020x is not in the bib", self.out())

    def test_note_skeleton(self):
        self.lit.add(["10.14722/ndss.2018.23204"])
        self.assertEqual(self.lit.note("mirsky2018kitsune"), 0)
        p = self.root / "notes" / "mirsky2018kitsune.md"
        text = p.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Kitsune (mirsky2018kitsune)"))
        self.assertIn("Y. Mirsky, T. Doitshman, Y. Elovici, and A. Shabtai", text)
        self.assertIn("| K1 |  |  |", text)
        p.write_text("mine", encoding="utf-8")
        self.lit.note("mirsky2018kitsune")
        self.assertEqual(p.read_text(encoding="utf-8"), "mine")
        self.assertEqual(self.lit.note("nobody2020x"), 1)

    def test_verify_the_demo_bib(self):
        self.demo()
        rc = self.lit.verify()
        out = self.out()
        self.assertIn("RESULT: 7 OK, 0 WARN, 0 FAIL", out, out)
        self.assertIn("antonakakis2017mirai [OpenAlex, by title]", out)
        self.assertEqual(rc, 0)
        self.assertTrue(list((self.root / ".cache" / "audit").glob("sources_*.md")))

    def test_verify_flags_a_wrong_entry(self):
        (self.root / "sources" / "references.bib").write_text(
            "@article{x2019, author={Smith, John}, title={A Paper That Is Not This One}, journal={Sensors},"
            " year={2019}, doi={10.3390/s23135941}}\n"
            "@misc{y2020, author={Roe, R.}, title={Nowhere to Be Found}, year={2020}}\n"
            "@misc{z2021, title={A Vendor Page}, url={https://example.org/page}, year={2021}}\n", encoding="utf-8")
        self.assertEqual(self.lit.verify(), 1)
        out = self.out()
        self.assertIn("FAIL x2019", out)
        self.assertIn("title does not match the record", out)
        self.assertIn("first author differs", out)
        self.assertIn("FAIL y2020", out)
        self.assertIn("NOT FOUND", out)
        self.assertIn("OK   z2021", out)
        self.assertIn("a web page or software", out)

    def test_verify_cross_checks_drafts_bib_and_catalogue(self):
        self.lit.add(["10.14722/ndss.2018.23204", "10.1109/MPRV.2018.03367731"])
        self.lit.exclude(["meidan2018nbaiot"], why="off topic")
        (self.root / "drafts").mkdir()
        (self.root / "drafts" / "ch1.md").write_text(
            "Text [@mirsky2018kitsune], [@meidan2018nbaiot] and [@ghost2020x].\n", encoding="utf-8")
        self.lines.clear()
        self.assertEqual(self.lit.verify(), 1)
        out = self.out()
        self.assertIn("FAIL `ghost2020x` is cited in ch1.md but is not in the bib", out)
        self.assertIn("WARN `meidan2018nbaiot` is cited in ch1.md, but the catalogue excludes it (off topic)", out)

    def test_cross_check_skips_the_draft_format_and_comments(self):
        """drafts/README.md cites example keys, and the proposal's skeleton names [@key] in a
        comment: neither is a citation (found in the v0.3 demo)."""
        self.lit.add(["10.14722/ndss.2018.23204"])
        (self.root / "drafts").mkdir()
        (self.root / "drafts" / "README.md").write_text("A citation: [@someone2019example].\n", encoding="utf-8")
        (self.root / "drafts" / "proposal.md").write_text(
            "<!--\n[@key] citations to the bib\n-->\nText [@mirsky2018kitsune].\n", encoding="utf-8")
        self.lines.clear()
        self.lit.verify()
        out = self.out()
        self.assertNotIn("someone2019example", out)
        self.assertNotIn("`key`", out)
        self.assertIn("RESULT: 1 OK, 0 WARN, 0 FAIL", out)

    def test_claims_on_the_demo_draft(self):
        self.demo()
        rc = self.lit.claims(DEMO / "drafts" / "ch1_introduction.md")
        out = self.out()
        self.assertIn(", 0 not found.", out, out)
        self.assertIn("RESULT: PASS", out)
        self.assertEqual(rc, 0)

    def test_claims_catch_a_changed_number(self):
        self.demo()
        draft = (DEMO / "drafts" / "ch1_introduction.md").read_text(encoding="utf-8")
        p = self.root / "ch1.md"
        p.write_text(draft.replace("about 5,400 with", "about 5,900 with"), encoding="utf-8")
        self.assertEqual(self.lit.claims(p), 1)
        self.assertIn("**5,900**", self.out())

    def test_claims_finds_a_draft_from_a_subfolder(self):
        self.demo()
        (self.root / "drafts").mkdir(exist_ok=True)
        shutil.copy(DEMO / "drafts" / "ch1_introduction.md", self.root / "drafts" / "ch1.md")
        (self.root / "notes").mkdir(exist_ok=True)
        here = os.getcwd()
        os.chdir(self.root / "notes")
        try:
            self.assertEqual(self.lit.claims(Path("drafts/ch1.md")), 0)
        finally:
            os.chdir(here)
        self.assertIn("RESULT: PASS", self.out())

    def test_check_notes(self):
        self.demo()
        (self.root / "notes" / "gaps.md").write_text(
            "# Gaps\n\n## G1. Throughput was measured on one core only\n\nEvidence: mirsky2018kitsune:K4.\n",
            encoding="utf-8")
        rc = self.lit.check_notes()
        self.assertIn("notes: 7, facts: 45", self.out())
        self.assertIn("RESULT: PASS", self.out())
        self.assertEqual(rc, 0)


class Coverage(Workspace):
    def test_coverage(self):
        kit = json.loads(fixture("oa_work_kitsune.json"))
        cic = json.loads(fixture("oa_work_ciciot.json"))
        shared = kit["referenced_works"][:2]
        cic["referenced_works"] = shared + ["https://openalex.org/W1"]
        mirai = json.loads(fixture("oa_title_mirai.json"))
        details = {"meta": {"count": 2}, "results": [dict(mirai["results"][0], id=shared[0]),
                                                     dict(mirai["results"][1], id=shared[1])]}
        net = FakeNet({r"works/doi:10\.3390": (200, json.dumps(cic).encode(), {}),
                       r"works/W\d+\?": (404, b"", {}),
                       r"filter=openalex_id": (200, json.dumps(details).encode(), {}),
                       r"filter=cites": (200, json.dumps(mirai).encode(), {})})
        lt = self.make(net)
        lt.add(["10.14722/ndss.2018.23204", "10.3390/s23135941"])
        self.lines.clear()
        self.assertEqual(lt.coverage(), 0)
        out = self.out()
        self.assertIn("2 included sources, 2 of them in OpenAlex.", out)
        self.assertIn("## Cited by two or more of your sources, not in your catalogue (2)", out)
        self.assertIn("- cited by 2: 2017 Antonakakis et al.", out)
        self.assertIn("## The most cited works that cite your sources", out)

    def test_coverage_lists_works_the_batch_misses(self):
        # OpenAlex's list filter leaves out some works that a lookup by ID finds:
        # each shared reference must still be listed, never dropped.
        kit = json.loads(fixture("oa_work_kitsune.json"))
        cic = json.loads(fixture("oa_work_ciciot.json"))
        first, second = kit["referenced_works"][:2]
        cic["referenced_works"] = [first, second, "https://openalex.org/W999"]
        kit["referenced_works"] = kit["referenced_works"] + ["https://openalex.org/W999"]
        mirai = json.loads(fixture("oa_title_mirai.json"))
        batch = {"meta": {"count": 1}, "results": [dict(mirai["results"][0], id=first)]}
        single = dict(mirai["results"][1], id=second)
        wid = second.rsplit("/", 1)[-1]
        net = FakeNet({r"works/doi:10\.14722": (200, json.dumps(kit).encode(), {}),
                       r"works/doi:10\.3390": (200, json.dumps(cic).encode(), {}),
                       rf"works/{wid}\?": (200, json.dumps(single).encode(), {}),
                       r"works/W\d+\?": (404, b"", {}),
                       r"filter=openalex_id": (200, json.dumps(batch).encode(), {}),
                       r"filter=cites": (200, json.dumps({"meta": {"count": 0}, "results": []}).encode(), {})})
        lt = self.make(net)
        lt.add(["10.14722/ndss.2018.23204", "10.3390/s23135941"])
        self.lines.clear()
        self.assertEqual(lt.coverage(), 0)
        out = self.out()
        self.assertIn("not in your catalogue (3)", out)
        self.assertEqual(out.count("- cited by 2: "), 3)
        self.assertIn("- cited by 2: 2017 Antonakakis et al.", out)      # from the list filter
        self.assertIn("- cited by 2: 2023 Lauria, “Understanding the MIRAI", out)   # looked up by ID
        self.assertIn("- cited by 2: W999 (OpenAlex gave no details)", out)


class Imports(Workspace):
    def test_import_bib_keeps_keys_and_checks(self):
        src = self.root / "export.bib"
        src.write_text(
            "@article{nbaiot, author={Meidan, Yair}, title={N-BaIoT: Network-Based Detection of IoT Botnet Attacks"
            " Using Deep Autoencoders}, journal={IEEE Pervasive Comput.}, year={2018}, doi={10.1109/MPRV.2018.03367731}}\n"
            "@article{wrong, author={Smith, J.}, title={Something Else Entirely}, year={2023},"
            " doi={10.3390/s23135941}}\n", encoding="utf-8")
        self.assertEqual(self.lit.import_bib(src, "detection"), 1)
        e = self.bib()
        self.assertEqual(list(e), ["nbaiot"])
        self.assertEqual(len(e["nbaiot"]["names"]), 7)                   # from the record, not the export
        self.assertIn("does not match the record", self.out())
        self.assertEqual(self.cat()["nbaiot"]["why"], "imported from export.bib")

    def test_import_bib_keeps_the_students_text_when_only_openalex_knows_the_work(self):
        src = self.root / "export.bib"
        shutil.copy(DEMO / "sources" / "references.bib", src)
        self.assertEqual(self.lit.import_bib(src, "demo"), 0, self.out())
        e = self.bib()
        self.assertEqual(set(e), set(bib.load(src)))                       # every key kept
        self.assertEqual(e["antonakakis2017mirai"]["title"], "Understanding the {Mirai} Botnet")
        self.assertEqual(self.cat()["antonakakis2017mirai"]["checked"].split(" ", 1)[1], "OpenAlex, by title")

    def test_import_pdfs(self):
        folder = self.root / "inbox"
        if not tiny_pdf(folder / "paper1.pdf", ["Kitsune: An Ensemble of Autoencoders for Online\n"
                                                "Network Intrusion Detection\nDOI: 10.14722/ndss.2018.23204"]):
            self.skipTest("PyMuPDF is not installed")
        tiny_pdf(folder / "mystery.pdf", ["No identifier here at all"])
        self.assertEqual(self.lit.import_pdfs(folder, "detection"), 1)
        self.assertTrue((self.root / "sources" / "papers" / "detection" / "mirsky2018kitsune.pdf").exists())
        self.assertTrue((folder / "paper1.pdf").exists())                 # copied, never moved
        self.assertIn("mirsky2018kitsune", self.bib())
        self.assertIn("mystery.pdf: no DOI or arXiv ID", self.out())


class Cli(Workspace):
    def test_main_outside_a_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            old = sys.stdout
            try:
                sys.stdout = buf
                sys.stdout.reconfigure = lambda **kw: None
                rc = lit.main(["--workspace", d, "list"])
            finally:
                sys.stdout = old
            self.assertEqual(rc, 2)
            self.assertIn("thesis.yaml", buf.getvalue())


if __name__ == "__main__":
    unittest.main()

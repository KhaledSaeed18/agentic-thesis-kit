"""Records from each service, keys, BibTeX and the record comparison.

    py -m unittest discover -s engine/tests
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litfake import ENGINE, fixture  # noqa: E402

sys.path.insert(0, str(ENGINE))
import bib  # noqa: E402
import records as rec  # noqa: E402

DEMO_BIB = ENGINE.parent / "examples" / "demo-thesis" / "sources" / "references.bib"


def crossref(doi_file: str) -> dict:
    return rec.from_crossref(json.loads(fixture(doi_file))["message"])


class Identifiers(unittest.TestCase):
    def test_parse(self):
        cases = {
            "10.14722/ndss.2018.23204": ("doi", "10.14722/ndss.2018.23204"),
            "https://doi.org/10.1109/MPRV.2018.03367731": ("doi", "10.1109/mprv.2018.03367731"),
            "doi:10.3390/s23135941.": ("doi", "10.3390/s23135941"),
            "arXiv:1802.09089v2": ("arxiv", "1802.09089"),
            "1802.09089": ("arxiv", "1802.09089"),
            "1802.09089v3": ("arxiv", "1802.09089"),
            "https://arxiv.org/abs/1805.03409": ("arxiv", "1805.03409"),
            "https://arxiv.org/pdf/1706.03762v7": ("arxiv", "1706.03762"),
            "10.48550/arXiv.1706.03762": ("arxiv", "1706.03762"),
            "arXiv:cs/0112017": ("arxiv", "cs/0112017"),
            "W2741809807": ("openalex", "W2741809807"),
            "https://openalex.org/W2741809807": ("openalex", "W2741809807"),
            "PMC10346235": ("pmcid", "PMC10346235"),
            "pmc10346235": ("pmcid", "PMC10346235"),
            "Kitsune autoencoders": ("unknown", "Kitsune autoencoders"),
        }
        for s, want in cases.items():
            with self.subTest(s=s):
                self.assertEqual(rec.parse_identifier(s), want)

    def test_split_name(self):
        self.assertEqual(rec.split_name("Ali A. Ghorbani"), {"family": "Ghorbani", "given": "Ali A."})
        self.assertEqual(rec.split_name("Ludwig van Beethoven"), {"family": "van Beethoven", "given": "Ludwig"})
        self.assertEqual(rec.split_name("Mirsky, Yisroel"), {"family": "Mirsky", "given": "Yisroel"})
        self.assertEqual(rec.split_name("Plato"), {"family": "Plato", "given": ""})


class FromServices(unittest.TestCase):
    def test_crossref_conference(self):
        r = crossref("crossref_10_14722_ndss_2018_23204.json")
        self.assertEqual(r["kind"], "conference")
        self.assertEqual(r["year"], 2018)
        self.assertEqual(len(r["authors"]), 4)
        self.assertEqual(r["authors"][0]["family"], "Mirsky")
        self.assertEqual(r["place"], "San Diego, CA")
        self.assertIn("Network and Distributed System Security Symposium", r["venue"])

    def test_crossref_journal(self):
        r = crossref("crossref_10_1109_MPRV_2018_03367731.json")
        self.assertEqual((r["kind"], r["volume"], r["issue"], r["pages"], r["month"]),
                         ("journal", "17", "3", "12-22", 7))
        self.assertEqual(r["venue"], "IEEE Pervasive Computing")

    def test_crossref_lncs_chapter_is_a_conference_paper_with_a_series(self):
        r = crossref("crossref_10_1007_978-3-319-24574-4_28.json")
        self.assertEqual(r["kind"], "conference")
        self.assertEqual(r["series"], "Lecture Notes in Computer Science")
        self.assertIn("MICCAI 2015", r["venue"])

    def test_crossref_book(self):
        r = crossref("crossref_10_1007_978-0-387-84858-7.json")
        self.assertEqual(r["kind"], "book")
        self.assertEqual(r["series"], "Springer Series in Statistics")
        self.assertTrue(r["isbn"])

    def test_crossref_retraction_notice(self):
        m = json.loads(fixture("crossref_10_3390_s23135941.json"))["message"]
        self.assertFalse(rec.from_crossref(m)["is_retracted"])
        m["updated-by"] = [{"type": "retraction", "DOI": "10.3390/x"}]
        self.assertTrue(rec.from_crossref(m)["is_retracted"])

    def test_datacite_dataset(self):
        r = rec.from_datacite(json.loads(fixture("datacite_iot23.json"))["data"]["attributes"])
        self.assertEqual((r["kind"], r["year"], r["version"], r["publisher"]), ("dataset", 2020, "1.0.0", "Zenodo"))
        self.assertEqual([a["family"] for a in r["authors"]], ["Garcia", "Parmisano", "Erquiaga"])

    def test_csl(self):
        r = rec.from_csl(json.loads(fixture("csl_ieee_nbaiot.json")))
        self.assertEqual(r["kind"], "journal")
        self.assertEqual(r["doi"], "10.1109/mprv.2018.03367731")

    def test_arxiv(self):
        found = rec.from_arxiv_atom(fixture("arxiv_kitsune_nbaiot.xml").decode())
        by_id = {r["arxiv"]: r for r in found}
        self.assertEqual(set(by_id), {"1805.03409", "1802.09089"})
        self.assertEqual(by_id["1805.03409"]["published_doi"], "10.1109/mprv.2018.03367731")
        self.assertIsNone(by_id["1802.09089"]["published_doi"])
        self.assertEqual(by_id["1802.09089"]["oa_pdf"], "https://arxiv.org/pdf/1802.09089")

    def test_openalex(self):
        r = rec.from_openalex(json.loads(fixture("oa_work_kitsune.json")))
        self.assertEqual(r["kind"], "conference")
        self.assertEqual(r["arxiv"], "1802.09089")          # from its arXiv location
        self.assertEqual(r["doi"], "10.14722/ndss.2018.23204")
        self.assertFalse(r["is_retracted"])
        mirai = json.loads(fixture("oa_title_mirai.json"))["results"][0]
        r = rec.from_openalex(mirai)
        self.assertEqual((r["kind"], r["year"], r["pages"]), ("conference", 2017, "1093-1110"))

    def test_abstract_from_index(self):
        self.assertEqual(rec.abstract_from_index({"b": [1], "a": [0], "c": [2]}), "a b c")


class Keys(unittest.TestCase):
    def test_make_key(self):
        r = crossref("crossref_10_14722_ndss_2018_23204.json")
        self.assertEqual(rec.make_key(r, set()), "mirsky2018kitsune")
        self.assertEqual(rec.make_key(r, {"mirsky2018kitsune"}), "mirsky2018kitsunea")
        self.assertEqual(rec.make_key(r, {"mirsky2018kitsune", "mirsky2018kitsunea"}), "mirsky2018kitsuneb")

    def test_stop_words_and_accents(self):
        r = rec.empty_record() | {"authors": [{"family": "Müller-Šimić", "given": "A"}], "year": 2020,
                                  "title": "On the Use of Autoencoders"}
        self.assertEqual(rec.make_key(r, set()), "mullersimic2020use")

    def test_names_given_as_one_string(self):
        """Some records give each author as one string, sometimes with a title (found in the v0.3 demo)."""
        def key(name):
            r = rec.empty_record() | {"authors": [{"literal": name}], "year": 2026, "title": "Behavioral Models"}
            return rec.make_key(r, set())
        self.assertEqual(key("Dr. Jane Q. Doe"), "doe2026behavioral")
        self.assertEqual(key("Prof Jane Doe"), "doe2026behavioral")
        self.assertEqual(key("Doe, Jane"), "doe2026behavioral")
        self.assertEqual(key("World Health Organization"), "worldhealthorganizat2026behavioral")
        self.assertEqual(key("Zenodo"), "zenodo2026behavioral")
        self.assertEqual(key("Dr."), "dr2026behavioral")
        # A whole name in the family field, with no given name (a Crossref record did this).
        r = rec.empty_record() | {"authors": [{"family": "Dr. Jane Doe", "given": ""}], "year": 2026,
                                  "title": "Behavioral Models"}
        self.assertEqual(rec.make_key(r, set()), "doe2026behavioral")
        r["authors"] = [{"family": "van der Berg", "given": "Anna"}]
        self.assertEqual(rec.make_key(r, set()), "vanderberg2026behavioral")

    def test_titles_are_dropped_from_names(self):
        """A reference line never shows "Dr." (a v0.3 follow-up); an organisation keeps its name."""
        self.assertEqual(rec.drop_title("Dr. Jane Q. Doe"), "Jane Q. Doe")
        self.assertEqual(rec.drop_title("Prof. Dr. Jane Doe"), "Jane Doe")
        self.assertEqual(rec.drop_title("Dr. Ambedkar University"), "Dr. Ambedkar University")
        self.assertEqual(rec.drop_title("Dr."), "Dr.")
        self.assertEqual(rec.split_name("Dr. Ali A. Ghorbani"), {"family": "Ghorbani", "given": "Ali A."})
        self.assertEqual(rec._people([{"literal": "Dr. Jane Doe"}, {"family": "Dr. John Roe", "given": ""},
                                      {"family": "Drake", "given": "Dr."}]),
                         [{"literal": "Jane Doe"}, {"family": "John Roe", "given": ""},
                          {"family": "Drake", "given": "Dr."}])


class BibTeX(unittest.TestCase):
    def round_trip(self, r: dict, key: str) -> dict:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.bib"
            p.write_text(rec.bibtex(r, key), encoding="utf-8")
            return bib.load(p)[key]

    def test_entries_parse_and_format(self):
        cases = [
            ("crossref_10_14722_ndss_2018_23204.json", "inproceedings", "conference"),
            ("crossref_10_1109_MPRV_2018_03367731.json", "article", "journal"),
            ("crossref_10_3390_s23135941.json", "article", "journal"),
            ("crossref_10_1007_978-0-387-84858-7.json", "book", "book"),
            ("crossref_10_1007_978-3-319-24574-4_28.json", "inproceedings", "conference"),
        ]
        for name, typ, kind in cases:
            with self.subTest(name=name):
                r = crossref(name)
                e = self.round_trip(r, "k")
                self.assertEqual(e["type"], typ)
                self.assertEqual(e["kind"], kind)
                self.assertEqual(rec.norm_doi(e["doi"]), r["doi"])
                text = bib.format_entry(e)
                self.assertIn(str(r["year"]), text)
                self.assertEqual(rec.compare(e, r, plain=bib.tex), [], text)

    def test_title_braces_and_escapes(self):
        self.assertEqual(rec.bib_title("CICIoT2023: A Dataset for IoT & 5G"),
                         "{CICIoT2023}: A Dataset for {IoT} \\& {5G}")
        self.assertEqual(rec.bib_value("50% of R&D_x"), "50\\% of R\\&D\\_x")
        self.assertEqual(rec.bib_title("N-BaIoT—Network-Based Real-Time U-Net in AI"),
                         "{N-BaIoT}—Network-Based Real-Time {U-Net} in {AI}")

    def test_dataset_and_preprint(self):
        r = rec.from_datacite(json.loads(fixture("datacite_iot23.json"))["data"]["attributes"])
        e = self.round_trip(r, "garcia2020iot23")
        self.assertEqual((e["type"], e["publisher"], e["version"]), ("dataset", "Zenodo", "1.0.0"))
        arx = rec.from_arxiv_atom(fixture("arxiv_kitsune_nbaiot.xml").decode())
        kit = next(x for x in arx if x["arxiv"] == "1802.09089")
        e = self.round_trip(kit, "mirsky2018kitsune")
        self.assertEqual((e["type"], e["kind"], e["eprint"]), ("misc", "arxiv", "1802.09089"))
        self.assertIn("arXiv:1802.09089", bib.format_entry(e))

    def test_generated_entries_match_the_demo_bib(self):
        """The demo thesis's hand-checked entries agree with generated ones."""
        demo = bib.load(DEMO_BIB)
        for key, name in (("mirsky2018kitsune", "crossref_10_14722_ndss_2018_23204.json"),
                          ("meidan2018nbaiot", "crossref_10_1109_MPRV_2018_03367731.json"),
                          ("neto2023ciciot2023", "crossref_10_3390_s23135941.json")):
            with self.subTest(key=key):
                r = crossref(name)
                self.assertEqual(rec.compare(demo[key], r, plain=bib.tex), [])
                gen = self.round_trip(r, key)
                self.assertEqual(rec.norm_title(bib.tex(gen["title"])), rec.norm_title(bib.tex(demo[key]["title"])))


class Compare(unittest.TestCase):
    def setUp(self):
        self.r = crossref("crossref_10_1109_MPRV_2018_03367731.json")
        self.e = bib.load(DEMO_BIB)["meidan2018nbaiot"]

    def levels(self, e):
        return [lv for lv, _ in rec.compare(e, self.r, plain=bib.tex)]

    def test_wrong_title_fails(self):
        self.assertIn("FAIL", self.levels(self.e | {"title": "A Different Paper on Botnets"}))

    def test_wrong_first_author_fails(self):
        names = [{"last": "Smith", "first": "J", "middle": ""}] + self.e["names"][1:]
        self.assertIn("FAIL", self.levels(self.e | {"names": names}))

    def test_year_off_by_one_warns_more_fails(self):
        self.assertEqual(self.levels(self.e | {"year": "2019"}), ["WARN"])
        self.assertEqual(self.levels(self.e | {"year": "2015"}), ["FAIL"])

    def test_volume_and_pages(self):
        self.assertEqual(self.levels(self.e | {"volume": "18", "pages": "1--10"}), ["WARN", "WARN"])

    def test_retracted_fails(self):
        self.r["is_retracted"] = True
        self.assertEqual(self.levels(self.e), ["FAIL"])


if __name__ == "__main__":
    unittest.main()

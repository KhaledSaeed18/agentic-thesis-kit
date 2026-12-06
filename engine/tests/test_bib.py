"""bib.py: entry kinds and the IEEE text of each kind.

    py -m unittest discover -s engine/tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bib  # noqa: E402

ENTRIES = r"""
@book{hastie2009elements,
  author    = {Hastie, Trevor and Tibshirani, Robert and Friedman, Jerome},
  title     = {The Elements of Statistical Learning},
  edition   = {2},
  series    = {Springer Series in Statistics},
  publisher = {Springer},
  address   = {New York, NY},
  year      = {2009},
  doi       = {10.1007/978-0-387-84858-7}
}
@incollection{doe2020chapter,
  author    = {Doe, Jane},
  title     = {A Chapter on Detection},
  booktitle = {Handbook of Network Security},
  editor    = {Roe, Richard},
  publisher = {Springer},
  address   = {Cham},
  pages     = {10--20},
  year      = {2020}
}
@techreport{nist2012guide,
  author      = {{National Institute of Standards and Technology}},
  title       = {Guide to Intrusion Detection and Prevention Systems},
  institution = {NIST},
  number      = {SP 800-94},
  address     = {Gaithersburg, MD},
  year        = {2012},
  month       = feb
}
@phdthesis{roe2019thesis,
  author = {Roe, Richard},
  title  = {Learning Normal Traffic},
  school = {Example University},
  year   = {2019}
}
@mastersthesis{poe2021thesis,
  author = {Poe, Edgar},
  title  = {Small Detectors},
  school = {Example University},
  year   = {2021}
}
@inproceedings{ronneberger2015unet,
  author    = {Ronneberger, Olaf and Fischer, Philipp and Brox, Thomas},
  title     = {{U-Net}: Convolutional Networks for Biomedical Image Segmentation},
  booktitle = {Proceedings of the International Conference on Medical Image Computing and Computer-Assisted Intervention},
  series    = {Lecture Notes in Computer Science},
  pages     = {234--241},
  year      = {2015}
}
"""


class Kinds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        p = Path(cls.tmp.name) / "t.bib"
        p.write_text(ENTRIES, encoding="utf-8")
        cls.e = bib.load(p)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_kinds(self):
        want = {"hastie2009elements": "book", "doe2020chapter": "chapter", "nist2012guide": "report",
                "roe2019thesis": "thesis", "poe2021thesis": "thesis", "ronneberger2015unet": "conference"}
        self.assertEqual({k: self.e[k]["kind"] for k in want}, want)

    def test_book(self):
        t = bib.format_entry(self.e["hastie2009elements"])
        self.assertTrue(t.startswith("T. Hastie, R. Tibshirani, and J. Friedman, The Elements of Statistical Learning"), t)
        self.assertIn("2nd ed.", t)
        self.assertIn("New York, NY: Springer, 2009", t)
        self.assertIn("doi: 10.1007/978-0-387-84858-7", t)
        self.assertEqual(bib.italic_part(self.e["hastie2009elements"]), "The Elements of Statistical Learning")

    def test_chapter(self):
        t = bib.format_entry(self.e["doe2020chapter"])
        self.assertIn("“A Chapter on Detection,” in Handbook of Network Security", t)
        self.assertIn("R. Roe, Ed.", t)
        self.assertIn("Cham: Springer", t)
        self.assertIn("pp. 10–20", t)
        self.assertEqual(bib.italic_part(self.e["doe2020chapter"]), "Handbook of Network Security")

    def test_report(self):
        t = bib.format_entry(self.e["nist2012guide"])
        self.assertIn("National Institute of Standards and Technology", t)
        self.assertIn("NIST, Gaithersburg, MD", t)
        self.assertIn("SP 800-94", t)
        self.assertIn("Feb. 2012", t)

    def test_theses(self):
        self.assertIn("Ph.D. dissertation, Example University", bib.format_entry(self.e["roe2019thesis"]))
        self.assertIn("M.S. thesis, Example University", bib.format_entry(self.e["poe2021thesis"]))

    def test_proceedings_abbreviated(self):
        t = bib.format_entry(self.e["ronneberger2015unet"])
        self.assertIn("in Proc. International Conference on Medical Image Computing", t)
        self.assertIn("pp. 234–241", t)

    def test_proc(self):
        self.assertEqual(bib.proc("Proceedings of the 26th USENIX Security Symposium"), "Proc. 26th USENIX Security Symposium")
        self.assertEqual(bib.proc("Proceedings 2018 Network and Distributed System Security Symposium"),
                         "Proc. 2018 Network and Distributed System Security Symposium")
        self.assertEqual(bib.proc("Workshop on Things"), "Workshop on Things")


if __name__ == "__main__":
    unittest.main()

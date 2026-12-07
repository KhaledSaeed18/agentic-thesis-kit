"""Figures (figures.py): the style, made and imported figures, and the check, with no matplotlib.

    py -m unittest discover -s engine/tests
"""
import datetime as dt
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import figures as fg  # noqa: E402
import supervisor as sup  # noqa: E402

DAY = dt.date(2026, 12, 10)
THESIS_YAML = ("kit_version: 0.5.0\npack: liu-mcce\ntemplate: cce-2025-2026\npart: B\nstage: write\n"
               "report:\n  figure_width: 0.95\n")
# A figure script that writes an SVG by hand: 400 user units wide, text at FONT units.
SCRIPT = """import os, pathlib
rows = pathlib.Path("experiments/result.txt").read_text()
svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="400pt" height="250pt" viewBox="0 0 400 250">'
       '<text style="font-size: {font}px">' + rows + '</text></svg>')
pathlib.Path(os.environ["THESIS_FIGURE_OUT"]).write_text(svg)
"""


def png(width: int, height: int = 10) -> bytes:
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\x00" + b"\x00" * width * 3 for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "ws"
        for d in ("drafts/figures", "code/figures", "experiments", "log", "sources"):
            (self.root / d).mkdir(parents=True)
        (self.root / "thesis.yaml").write_text(THESIS_YAML, encoding="utf-8")
        (self.root / "experiments" / "result.txt").write_text("0.91", encoding="utf-8")
        (self.root / "sources" / "references.bib").write_text("@article{roe2024,\n  title={X}\n}\n",
                                                              encoding="utf-8")
        self.lines = []
        self.f = fg.Figures(sup.open_workspace(self.root, out=self.lines.append, today=DAY))

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, name="e1_f1", font=11):
        (self.root / "code" / "figures" / f"{name}.py").write_text(SCRIPT.replace("{font}", str(font)),
                                                                   encoding="utf-8")

    def draft(self, line):
        (self.root / "drafts" / "ch7.md").write_text(f"# Chapter 7\n\nText.\n\n{line}\n", encoding="utf-8")

    def check(self):
        self.lines.clear()
        rc = self.f.check()
        return rc, "\n".join(self.lines)


class Style(Base):
    def test_style_from_the_pack_and_template(self):
        self.assertEqual(self.f.text_width, 5.77)                      # A4, margins 1.5 and 1.0
        self.assertEqual(self.f.style(), 0)
        t = (self.root / "code" / "figures" / "thesis.mplstyle").read_text(encoding="utf-8")
        self.assertIn("font.serif: Times New Roman", t)
        self.assertIn("figure.figsize: 5.48,", t)
        self.assertIn("xtick.labelsize: 8", t)
        self.assertIn("svg.fonttype: none", t)
        self.assertIn("cycler('linestyle'", t)
        self.assertEqual(self.f.style(), 0)
        self.assertIn("up to date", self.lines[-1])


class Make(Base):
    def test_skeleton_then_make_then_stale(self):
        self.assertEqual(self.f.make("e1_f1"), 1)                       # writes a skeleton script
        self.assertIn("skeleton", self.lines[-1])
        self.script()
        self.assertEqual(self.f.make("e1_f1", ["experiments/*.txt"], "plot", "F1 of each method."), 0)
        side = self.f.read_sidecar(self.root / "drafts" / "figures" / "e1_f1.svg")
        self.assertEqual(side["kind"], "plot")
        self.assertEqual(list(side["inputs"]["files"]), ["experiments/result.txt"])
        self.draft("[FIGURE 7-1: file=drafts/figures/e1_f1.svg | caption=F1 of each method.]")
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        (self.root / "experiments" / "result.txt").write_text("0.95", encoding="utf-8")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("stale: 1 input file(s) changed: experiments/result.txt", out)
        self.assertEqual(self.f.make("e1_f1"), 0)                       # reuses the sidecar's inputs
        self.assertEqual(self.check()[0], 0)
        (self.root / "experiments" / "new.txt").write_text("x", encoding="utf-8")
        self.assertIn("1 input file(s) new", self.check()[1])
        self.assertEqual(fg.alt_text(self.root / "drafts" / "figures" / "e1_f1.svg"), "F1 of each method.")

    def test_small_text_is_reported(self):
        self.script(font=7)                    # 7 units in 400 at 5.48 in (394.6 pt): 6.9 pt
        self.f.make("e1_f1", ["experiments/*.txt"], "plot", "F1.")
        self.draft("[FIGURE 7-1: file=drafts/figures/e1_f1.svg | caption=F1.]")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("smallest text is 6.9 pt", out)

    def test_failing_script(self):
        (self.root / "code" / "figures" / "bad.py").write_text("raise SystemExit('no data')", encoding="utf-8")
        self.assertEqual(self.f.make("bad"), 1)
        self.assertIn("failed", self.lines[-1])


class Import(Base):
    def test_drawn_diagram_with_its_source(self):
        (self.root / "arch.svg").write_text('<svg width="300pt" viewBox="0 0 300 100"><text '
                                            'style="font-size: 10px">A</text></svg>', encoding="utf-8")
        (self.root / "arch.drawio").write_text("<mxfile/>", encoding="utf-8")
        self.assertEqual(self.f.import_(Path("arch.svg"), "architecture", "diagram", "The system's parts.",
                                        Path("arch.drawio"), "Student One"), 0)
        self.assertTrue((self.root / "code" / "figures" / "drawn" / "architecture.drawio").exists())
        self.draft("[FIGURE 6-1: file=drafts/figures/architecture.svg | caption=The system. | width=0.6]")
        self.assertEqual(self.check()[0], 0)
        (self.root / "code" / "figures" / "drawn" / "architecture.drawio").write_text("<mxfile>2</mxfile>",
                                                                                   encoding="utf-8")
        self.assertIn("editable source", self.check()[1])
        with self.assertRaises(ValueError):
            self.f.import_(Path("arch.svg"), "architecture", "diagram", "The system's parts.")
        self.assertEqual(self.f.import_(Path("arch.svg"), "architecture", "diagram", "The system's parts.",
                                        Path("code/figures/drawn/architecture.drawio"), "Student One",
                                        replace=True), 0)
        self.assertEqual(self.check()[0], 0)

    def test_low_resolution_photo(self):
        (self.root / "board.png").write_bytes(png(800))
        self.f.import_(Path("board.png"), "board", "photo", "The board.")
        self.draft("[FIGURE 7-2: file=drafts/figures/board.png | caption=The board.]")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("800 px wide is 146 dpi", out)
        self.assertEqual(fg.png_size(self.root / "board.png"), (800, 10))

    def test_adapted_figure_needs_a_citation(self):
        (self.root / "model.svg").write_text("<svg width='10pt'></svg>", encoding="utf-8")
        self.f.import_(Path("model.svg"), "model", "adapted", "A model.", adapted_from="roe2024")
        self.draft("[FIGURE 3-1: file=drafts/figures/model.svg | caption=The model.]")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("caption cites nothing", out)
        self.draft("[FIGURE 3-1: file=drafts/figures/model.svg | caption=The model. Adapted from [@roe2024].]")
        self.assertEqual(self.check()[0], 0)

    def test_missing_sidecar_unused_and_orphan(self):
        (self.root / "drafts" / "figures" / "loose.svg").write_text("<svg/>", encoding="utf-8")
        (self.root / "drafts" / "figures" / "orphan.fig.yaml").write_text("kind: plot\n", encoding="utf-8")
        self.draft("[FIGURE 1-1: file=drafts/figures/loose.svg | caption=Loose.]")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("has no sidecar", out)
        self.assertIn("orphan.fig.yaml has no picture", out)
        self.draft("Nothing placed.")
        self.assertIn("loose.svg is in no draft", self.check()[1])

    def test_the_drafts_readme_is_no_draft(self):
        import kit
        (self.root / "drafts" / "README.md").write_text(kit.DRAFTS_README, encoding="utf-8")
        self.assertIn("[FIGURE", kit.DRAFTS_README)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertNotIn("README", out)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Extract the text of each PDF into <out_dir>/<pdf name>.txt, with PyMuPDF.

One UTF-8 .txt per PDF, named after the PDF, with a form feed (\\f) between
pages, so a match can be traced to its page, as the literature engine does
(engine/papers.py). Files already extracted are skipped, so copies of a paper in several folders count
once (use --force to extract again). Typographic ligatures (U+FB00-FB06, such
as the "fi" ligature in "efficient") are expanded to plain letters; otherwise
overlap_check.py would split those words and miss a copied sentence.

Usage (Windows: `py`; elsewhere: `python3`):
  py pdftext.py OUT_DIR FILE.pdf|FOLDER [...] [--force]

A folder is searched recursively for *.pdf. In a thesis workspace:
  py pdftext.py .cache/papers_text sources/papers
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIGATURES = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl", 0xFB05: "st", 0xFB06: "st"}
# Control characters inside a page (some PDFs' figures extract as them, form feeds
# among them) become spaces, so the only form feeds are the page breaks.
CLEAN = {**{c: " " for c in [*range(32), 127] if c not in (9, 10)}, **LIGATURES}


def pdfs(args):
    for a in args:
        p = Path(a)
        if p.is_dir():
            yield from sorted(p.rglob("*.pdf"))
        else:
            yield p


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("inputs", nargs="+", help="PDF files or folders")
    parser.add_argument("--force", action="store_true", help="extract again files that already exist")
    args = parser.parse_args()
    try:
        import pymupdf
    except ImportError:
        sys.exit("PyMuPDF is not installed: py -m pip install --user pymupdf")

    pymupdf.TOOLS.mupdf_display_errors(False)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    done = skipped = failed = 0
    for path in pdfs(args.inputs):
        out = args.out_dir / (path.stem + ".txt")
        if out.exists() and not args.force:
            skipped += 1
            continue
        try:
            with pymupdf.open(path) as doc:
                text = "\f".join(page.get_text("text").translate(CLEAN) for page in doc)
        except Exception as e:  # noqa: BLE001  (report and go on)
            print(f"could not open: {path} ({e})")
            failed += 1
            continue
        out.write_text(text, encoding="utf-8")
        done += 1
    print(f"extracted {done}, already there {skipped}, failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

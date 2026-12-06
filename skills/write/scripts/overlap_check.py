#!/usr/bin/env python3
"""Find passages in a draft that closely match the text of the source papers.

It reports every run of at least --min-words consecutive words shared with a
source, ignoring case and punctuation. It finds copying, including from the
papers the draft cites, but not paraphrase, and it only knows the sources in
--sources (text files made by pdftext.py).

Usage (Windows: `py`; elsewhere: `python3`):
  py overlap_check.py DRAFT --sources .cache/papers_text [--min-words 8] [--stop-at References]

DRAFT is a Markdown or plain-text file. For text already placed in the Word
report, export it first, read-only, with the kit's engine (`word.py text`).
Everything after the last line that is only the --stop-at title (the reference
list) is left out, because reference lists always match other papers' lists.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WORD = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    # Rejoin words a PDF split across lines ("hyphen-\nated").
    return WORD.findall(re.sub(r"-\s*\n\s*", "", text).lower())


def find_runs(draft: list[str], source: list[str], n: int) -> list[tuple[int, int]]:
    """(start, length) of maximal runs of the draft found in the source."""
    index: dict[tuple, list[int]] = {}
    for i in range(len(source) - n + 1):
        index.setdefault(tuple(source[i:i + n]), []).append(i)
    runs = []
    i = 0
    while i <= len(draft) - n:
        best = 0
        for j in index.get(tuple(draft[i:i + n]), []):
            length = n
            while (i + length < len(draft) and j + length < len(source)
                   and draft[i + length] == source[j + length]):
                length += 1
            best = max(best, length)
        if best:
            runs.append((i, best))
            i += best
        else:
            i += 1
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("draft", type=Path)
    parser.add_argument("--sources", type=Path, required=True, help="folder of .txt files made by pdftext.py")
    parser.add_argument("--min-words", type=int, default=8)
    parser.add_argument("--stop-at", default="References", help="title of the reference list (default References)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if args.draft.suffix.lower() == ".docx":
        sys.exit("a .docx cannot be read here: export its text with the kit's engine (`word.py text OUT.txt`)")
    source_files = sorted(args.sources.glob("*.txt"))
    if not source_files:
        sys.exit(f"no .txt sources in {args.sources}: run pdftext.py first")

    text = args.draft.read_text(encoding="utf-8")
    titles = list(re.finditer(rf"^\s*{re.escape(args.stop_at)}\s*$", text, re.I | re.M))
    if titles:
        text = text[:titles[-1].start()]

    draft = tokens(text)
    covered: set[int] = set()
    found = []
    for path in source_files:
        source = tokens(path.read_text(encoding="utf-8", errors="ignore"))
        for start, length in find_runs(draft, source, args.min_words):
            found.append((length, start, path.stem))
            covered.update(range(start, start + length))

    print(f"draft words: {len(draft)} | sources checked: {len(source_files)} | minimum run: {args.min_words} words")
    share = 100 * len(covered) / max(len(draft), 1)
    print(f"words inside a matching run: {len(covered)} ({share:.1f}%)")
    if not found:
        print("no matching runs")
    for length, start, name in sorted(found, reverse=True):
        print(f"\n[{length} words] {name}\n  {' '.join(draft[start:start + length])}")
    print("\nnot seen by this check: paraphrase, web pages and papers without a PDF in the sources folder")
    return 0


if __name__ == "__main__":
    sys.exit(main())

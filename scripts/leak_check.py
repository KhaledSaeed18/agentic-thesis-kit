#!/usr/bin/env python3
"""Leak check: stop private terms from reaching this public repository.

Patterns come from local/denylist.txt, which is gitignored (docs/decisions.md, D9).
One pattern per line:
  - a plain line matches as a whole word or phrase, ignoring case;
  - "cs:" before a phrase matches it with case;
  - "re:" before a Python regular expression matches it, ignoring case;
  - blank lines and lines starting with "#" are skipped.

What is scanned:
  - every file git would publish (tracked files, plus untracked files that are
    not ignored), and each file's path;
  - the XML inside Office files (.docx, .dotx, .pptx, .xlsx), author fields included;
  - the raw bytes of PDFs, which catches metadata but not compressed page text;
  - with --commits, the author name and message of every commit.

Exit codes: 0 nothing found, 1 a match was found, 2 the denylist is missing or invalid.

Run from anywhere inside the repository:
    py -I scripts/leak_check.py --commits
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import zipfile
from pathlib import Path

OFFICE_SUFFIXES = {".docx", ".dotx", ".docm", ".pptx", ".potx", ".xlsx", ".xltx"}
PDF_SUFFIXES = {".pdf"}
# Tags that separate words in Office XML; other tags are removed without a space,
# so that a word split across two runs joins up again.
WORD_BREAK_TAGS = re.compile(r"</w:p>|<w:br\s*/>|<w:tab\s*/>|</a:p>|</si>|</c>")
ANY_TAG = re.compile(r"<[^>]+>")


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def repo_root() -> Path:
    here = Path(__file__).resolve().parent
    return Path(git(here, "rev-parse", "--show-toplevel").strip())


def phrase_regex(phrase: str, flags: int) -> re.Pattern[str]:
    """Match a phrase as whole words. Only letters and digits count as part of a word,
    so a term joined by "_" or "-" (as in file names and code) still matches."""
    words = phrase.split()
    body = r"[\s_\-]+".join(re.escape(w) for w in words)
    return re.compile(rf"(?<![^\W_]){body}(?![^\W_])", flags)


def load_patterns(path: Path) -> list[tuple[int, re.Pattern[str]]]:
    patterns = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        try:
            if text.startswith("re:"):
                patterns.append((number, re.compile(text[3:].strip(), re.IGNORECASE)))
            elif text.startswith("cs:"):
                patterns.append((number, phrase_regex(text[3:].strip(), 0)))
            else:
                patterns.append((number, phrase_regex(text, re.IGNORECASE)))
        except re.error as error:
            raise ValueError(f"denylist line {number}: {error}") from error
    if not patterns:
        raise ValueError("the denylist has no patterns")
    return patterns


def office_text(path: Path) -> str:
    parts = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith((".xml", ".rels")):
                xml = archive.read(name).decode("utf-8", errors="replace")
                xml = WORD_BREAK_TAGS.sub(" ", xml)
                parts.append(f"[{name}] " + ANY_TAG.sub("", xml))
    return "\n".join(parts)


def file_text(path: Path) -> tuple[str | None, str]:
    """Return (text, how) for a file; text is None when it cannot be scanned."""
    suffix = path.suffix.lower()
    if suffix in OFFICE_SUFFIXES:
        try:
            return office_text(path), "office"
        except zipfile.BadZipFile:
            return None, "office file that is not a valid zip"
    data = path.read_bytes()
    if suffix in PDF_SUFFIXES:
        return data.decode("latin-1"), "pdf raw bytes (compressed page text not scanned)"
    if b"\0" in data[:8192]:
        return None, "binary"
    return data.decode("utf-8", errors="replace"), "text"


def scan(label: str, text: str, patterns, hits: list[str]) -> None:
    for line_number, line in enumerate(text.splitlines(), 1):
        for pattern_line, pattern in patterns:
            match = pattern.search(line)
            if match:
                start = max(match.start() - 30, 0)
                snippet = line[start : match.end() + 30].strip()
                hits.append(f"{label}:{line_number}: denylist line {pattern_line}: ...{snippet}...")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--commits", action="store_true", help="also scan commit authors and messages")
    parser.add_argument("--denylist", help="pattern file (default: local/denylist.txt)")
    args = parser.parse_args()

    root = repo_root()
    denylist = Path(args.denylist) if args.denylist else root / "local" / "denylist.txt"
    if not denylist.is_file():
        print(f"Leak check cannot run: {denylist} not found. Create it first (docs/decisions.md, D9).")
        return 2
    try:
        patterns = load_patterns(denylist)
    except ValueError as error:
        print(f"Leak check cannot run: {error}")
        return 2

    hits: list[str] = []
    skipped: list[str] = []

    tracked_private = git(root, "ls-files", "--", "local").split()
    for path in tracked_private:
        hits.append(f"{path}: files under local/ must never be tracked")

    files = [p for p in git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0") if p]
    for relative in sorted(set(files)):
        scan(f"(path) {relative}", relative, patterns, hits)
        path = root / relative
        if not path.is_file():
            continue
        text, how = file_text(path)
        if text is None:
            skipped.append(f"{relative} ({how})")
            continue
        scan(relative, text, patterns, hits)

    commit_count = 0
    if args.commits:
        try:
            log = git(root, "log", "--all", "--format=%H%x1f%an%x1f%B%x1e")
        except RuntimeError:
            log = ""  # no commits yet
        for record in filter(None, (r.strip() for r in log.split("\x1e"))):
            sha, author, message = (record.split("\x1f") + ["", ""])[:3]
            commit_count += 1
            scan(f"(commit {sha[:8]} author)", author, patterns, hits)
            scan(f"(commit {sha[:8]} message)", message, patterns, hits)

    print(f"Leak check: {len(files)} files, {commit_count} commits, {len(patterns)} patterns.")
    if skipped:
        print("Not scanned (look at these yourself):")
        for item in skipped:
            print(f"  {item}")
    if hits:
        print(f"FOUND {len(hits)} match(es). Remove them before pushing:")
        for hit in hits:
            print(f"  {hit}")
        return 1
    print("Nothing found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Check the numbers in a draft, the notes and the gap list against the sources.

    check_draft(draft, texts, notes)   every number in a cited sentence or table row,
                                       looked up in the cited sources' text and notes
    check_notes(notes, bib_keys, texts) the notes' tables, and their numbers in the text
    check_gaps(gaps, notes)            every key:ID the gap list cites exists

A number is found when the same value is in the source's text or note. The
text keeps page breaks (papers.py), so a match gives its page. What cannot be
checked (no text and no note) is said, never passed over. Matching a number
does not prove that the sentence is right: the check finds numbers that are
in no cited source, which are the likeliest errors. Reading the sentences
against the source is still the writer's job.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from papers import page_of

# Where a draft's text ends (the same rule as place_draft.py).
END = re.compile(r"^## (Abbreviations used|Changes|Notes|Carried forward|Promises this chapter makes|References)\b")
CITE = re.compile(r"\[@([^\]\s,;]+)\]")
MARKER = re.compile(r"\[(XREF|AUTHORS):[^\]]*\]")
# A result traced to a run (D49): the number and its marker, checked by experiments.py check.
RUN_MARK = re.compile(r"-?\d+(?:\.\d+)?\s*%?\s*\[RUN:[^\]]*\]")
RUNTABLE = re.compile(r"<!--\s*RUNTABLE:")
FIGURE = re.compile(r"^\[FIGURE [^:]+: file=.+? \| caption=(.+?)(?: \| width=[\d.]+)?\]$")
TABLE = re.compile(r"^\[TABLE [^:]+: caption=(.+?)(?: \| widths=[\d., ]+)?\]$")
URL = re.compile(r"https?://\S+")

WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
        "ninety": 90}
UNITS = "one|two|three|four|five|six|seven|eight|nine"
# Spelled numbers. "one" and "zero" alone are left out: "one of the", "zero-day".
WORD_NUM = re.compile(rf"\b(?:({'|'.join(TENS)})(?:[-\s]({UNITS}))?|"
                      r"(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
                      r"fifteen|sixteen|seventeen|eighteen|nineteen))\b", re.I)
# A number in digits: 1,000  5,400  0.007  99.9  600  1 000 (thin spaces only).
DIGITS = re.compile(r"(?<![\w.])(?<![A-Za-z]-)(\d{1,3}(?:[,  ]\d{3})+|\d+)(\.\d+)?(?:\s?(%))?")
# A number right after a label that names a part of a document ("Chapters 1 to 5",
# "Section 4.2", "Table 3", "RQ 2", "Week 6", "p. 12"), or a list or range after
# one, is a reference, not a claim (D35).
LABEL_BEFORE = re.compile(r"\b(?:chapters?|sections?|parts?|figures?|figs?\.|tables?|appendix|appendices|rq|steps?|"
                          r"phases?|stages?|weeks?|months?|semesters?|pages?|pp?\.)\s+"
                          r"(?:\d+(?:\.\d+)*\s*(?:,|and|or|to|through|–|-)\s*)*$", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])[\"”)]?\s+(?=[A-Z\[“(])")
ABBREV = re.compile(r"\b(e\.g|i\.e|et al|cf|vs|Fig|Figs|Eq|No|approx|Sec|Ch|pp|p|Dr|Prof|resp|incl|etc)\.$", re.I)


@dataclass
class Num:
    raw: str
    value: Decimal
    places: int                 # digits after the point, for rounding
    start: int
    end: int
    spelled: bool = False


@dataclass
class Unit:
    line: int
    text: str
    keys: list[str]
    kind: str                   # sentence | row | caption


@dataclass
class Found:
    num: Num
    where: list[str] = field(default_factory=list)
    rounded_from: str = ""

    @property
    def ok(self) -> bool:
        return bool(self.where)


# --------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------
def strip_markup(s: str) -> str:
    """The text a reader sees: no citations, cross-references, URLs or code."""
    s = CITE.sub(" ", s)
    s = MARKER.sub(" ", s)
    s = URL.sub(" ", s)
    s = re.sub(r"`[^`]*`", " ", s)
    return s


def numbers(text: str, spelled: bool = True, attached_ok: bool = False) -> list[Num]:
    """The numbers in a text. Numbers that are part of a name are skipped: a
    number right after a letter (CICIoT2023, IoT-23, Pi 3B's "3B") or right
    before one, unless attached_ok (sources write "174ms"). Versions such as
    1.0.0 are skipped."""
    out = []
    for m in DIGITS.finditer(text):
        after = text[m.end():m.end() + 1]
        if m.group(3) is None and after and (after.isalpha() and not attached_ok):
            continue
        if after == "." and re.match(r"\.\d", text[m.end():m.end() + 2]):
            continue                                     # 1.0.0, 802.11.3
        whole = re.sub(r"[,  ]", "", m.group(1))
        frac = m.group(2) or ""
        try:
            val = Decimal(whole + frac)
        except InvalidOperation:
            continue
        out.append(Num(m.group(0).strip(), val, len(frac) - 1 if frac else 0, m.start(), m.end()))
    if spelled:
        for m in WORD_NUM.finditer(text):
            if m.group(1):
                v = TENS[m.group(1).lower()] + (WORDS[m.group(2).lower()] if m.group(2) else 0)
            else:
                v = WORDS[m.group(3).lower()]
            out.append(Num(m.group(0), Decimal(v), 0, m.start(), m.end(), spelled=True))
    return sorted(out, key=lambda n: n.start)


def drop_references(text: str, nums: list[Num]) -> list[Num]:
    """The numbers of a text that are not references to a part of a document (D35)."""
    return [n for n in nums if not LABEL_BEFORE.search(text[:n.start])]


def value_index(text: str) -> dict[Decimal, list[int]]:
    """{value: [positions]} for every number in a source's text."""
    idx: dict[Decimal, list[int]] = {}
    text = re.sub(r"-\s*\n\s*(?=\d)", "", text)          # 1,0-\n00 split over lines (rare)
    for n in numbers(text, attached_ok=True):
        idx.setdefault(n.value.normalize(), []).append(n.start)
    return idx


def lookup(num: Num, idx: dict[Decimal, list[int]]) -> tuple[list[int], str]:
    """Positions of the value in an index, exact first, then values that round
    to it at the draft's precision (99.93 for 99.9). Returns (positions, the
    rounded value or '')."""
    exact = idx.get(num.value.normalize())
    if exact:
        return exact, ""
    if num.places or num.value != num.value.to_integral_value():
        q = Decimal(1).scaleb(-num.places)
        for v, pos in idx.items():
            try:
                if v != num.value and v.quantize(q) == num.value:
                    return pos, str(v)
            except InvalidOperation:
                continue
    return [], ""


# --------------------------------------------------------------------------
# Draft units
# --------------------------------------------------------------------------
def split_sentences(par: str) -> list[str]:
    parts, last = [], 0
    for m in SENTENCE_END.finditer(par):
        head = par[last:m.start()].rstrip("\"”)")
        if ABBREV.search(head):
            continue
        parts.append(par[last:m.start()].strip())
        last = m.end()
    parts.append(par[last:].strip())
    return [p for p in parts if p]


def draft_units(text: str) -> list[Unit]:
    """Sentences, table rows and captions of a draft, with their citation keys.
    Headings, comments and the end sections are left out."""
    lines = text.splitlines()
    units: list[Unit] = []
    in_comment = False
    run_table = False
    par: list[tuple[int, str]] = []

    def flush():
        if not par:
            return
        first = par[0][0]
        joined = " ".join(t for _, t in par)
        for s in split_sentences(joined):
            units.append(Unit(first, s, CITE.findall(s), "sentence"))
        par.clear()

    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if line.startswith("<!--"):
            flush()
            run_table = run_table or bool(RUNTABLE.match(line))
            in_comment = "-->" not in line
            continue
        if line == "[/TABLE]":
            run_table = False
        if END.match(line):
            break
        if not line or line.startswith("#") or line == "[/TABLE]" or re.fullmatch(r"\|?[-:| ]+\|?", line):
            flush()
            continue
        m = FIGURE.match(line) or TABLE.match(line)
        if m:
            flush()
            units.append(Unit(i, m.group(1), CITE.findall(m.group(1)), "caption"))
            continue
        if line.startswith("|"):
            flush()
            kind = ("run" if any(ch.isdigit() for ch in line) and units and units[-1].kind in ("run", "runhead")
                    else "runhead") if run_table else "row"
            units.append(Unit(i, line, CITE.findall(line), kind))
            continue
        if line.startswith(("- ", "* ")) or re.match(r"\d+\.\s", line):
            flush()
            par.append((i, re.sub(r"^([-*]|\d+\.)\s+", "", line)))
            flush()
            continue
        par.append((i, line))
    flush()
    return units


# --------------------------------------------------------------------------
# Sources: text and notes
# --------------------------------------------------------------------------
class Sources:
    """The text and the note of each source, read once."""

    def __init__(self, texts: Path, notes: Path, years: dict[str, str] | None = None):
        self.texts, self.notes = Path(texts), Path(notes)
        self.years = years or {}          # {key: the bib entry's year}: a table's Year column
        self._text: dict[str, str | None] = {}
        self._idx: dict[str, dict] = {}
        self._facts: dict[str, list[dict] | None] = {}

    def text(self, key: str) -> str | None:
        if key not in self._text:
            p = self.texts / f"{key}.txt"
            self._text[key] = p.read_text(encoding="utf-8", errors="replace") if p.exists() else None
        return self._text[key]

    def index(self, key: str) -> dict:
        if key not in self._idx:
            t = self.text(key)
            self._idx[key] = value_index(t) if t else {}
        return self._idx[key]

    def facts(self, key: str) -> list[dict] | None:
        if key not in self._facts:
            p = self.notes / f"{key}.md"
            self._facts[key] = parse_note(p.read_text(encoding="utf-8")) if p.exists() else None
        return self._facts[key]

    def find(self, num: Num, key: str) -> tuple[list[str], str]:
        where, rounded = [], ""
        t = self.text(key)
        if t:
            pos, rounded = lookup(num, self.index(key))
            if pos:
                pages = sorted({page_of(t, p) for p in pos} - {None})
                where.append(f"{key} text" + (f" p. {', '.join(map(str, pages[:4]))}" if pages else "")
                             + (" …" if len(pages) > 4 else ""))
        for f in self.facts(key) or []:
            pos, r = lookup(num, value_index(f["fact"]))
            if pos:
                where.append(f"{key}:{f['id']}" + (f" ({f['where']})" if f["where"] else ""))
                rounded = rounded or r
                break
        if not where and str(num.value) == str(self.years.get(key, "")).strip()[:4]:
            where.append(f"{key} bib entry (year)")
        return where, rounded


def parse_note(text: str) -> list[dict]:
    """The rows of a note's fact table: [{id, fact, where, line}]."""
    rows, header = [], None
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s.startswith("|"):
            if header is not None and rows:
                header = None
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            if cells and cells[0].lower() == "id":
                header = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        row = dict(zip(header, cells + [""] * (len(header) - len(cells))))
        rows.append({"id": row.get("id", ""), "fact": row.get("fact", ""), "where": row.get("where", ""),
                     "line": i})
    return rows


# --------------------------------------------------------------------------
# The checks
# --------------------------------------------------------------------------
@dataclass
class DraftResult:
    checked: list[tuple[Unit, list[Found]]]
    no_source: list[tuple[Unit, list[str]]]     # cited, but no key has text or a note
    uncited: list[tuple[Unit, list[Num]]]       # numbers in sentences with no citation
    no_numbers: int                             # cited units with no number: check by reading
    runs: int = 0                               # results traced to runs: experiments.py check checks them

    @property
    def missing(self) -> list[tuple[Unit, Found]]:
        return [(u, f) for u, fs in self.checked for f in fs if not f.ok]


def check_draft(draft_text: str, src: Sources) -> DraftResult:
    res = DraftResult([], [], [], 0)
    for u in draft_units(draft_text):
        if u.kind == "runhead":
            continue
        if u.kind == "run":                     # a row of a table made by experiments.py table
            res.runs += 1
            continue
        res.runs += len(RUN_MARK.findall(u.text))
        plain = strip_markup(RUN_MARK.sub(" ", u.text))
        nums = drop_references(plain, numbers(plain))
        if not u.keys:
            digit_nums = [n for n in nums if not n.spelled]
            if digit_nums:
                res.uncited.append((u, digit_nums))
            continue
        if not nums:
            res.no_numbers += 1
            continue
        have = [k for k in u.keys if src.text(k) is not None or src.facts(k) is not None]
        if not have:
            res.no_source.append((u, u.keys))
            continue
        found = []
        for n in nums:
            f = Found(n)
            for k in have:
                w, r = src.find(n, k)
                f.where += w
                f.rounded_from = f.rounded_from or r
            found.append(f)
        res.checked.append((u, found))
    return res


def check_notes(notes: Path, bib_keys: set[str], texts: Path) -> tuple[list[tuple[str, str, str]], dict]:
    """Problems in the notes as (level, note, message), and {key: number of facts}."""
    out, counts = [], {}
    src = Sources(texts, notes)
    for p in sorted(Path(notes).glob("*.md")):
        if p.stem.lower() in ("readme", "gaps", "survey"):
            continue
        key = p.stem
        rows = parse_note(p.read_text(encoding="utf-8"))
        counts[key] = len(rows)
        if key not in bib_keys:
            out.append(("WARN", p.name, f"no bib entry with the key {key}"))
        if not rows:
            out.append(("WARN", p.name, "no fact table (| ID | Fact | Where |)"))
            continue
        seen = set()
        for r in rows:
            if not r["id"]:
                out.append(("FAIL", p.name, f"line {r['line']}: a fact without an ID"))
            elif r["id"] in seen:
                out.append(("FAIL", p.name, f"line {r['line']}: the ID {r['id']} is used twice"))
            seen.add(r["id"])
            if not r["where"]:
                out.append(("WARN", p.name, f"{r['id']}: says nowhere where the fact is in the source"))
            text = src.text(key)
            if text is None:
                continue
            idx = src.index(key)
            for n in numbers(r["fact"]):
                if n.spelled:
                    continue
                if not lookup(n, idx)[0]:
                    out.append(("WARN", p.name, f"{r['id']}: {n.raw} is not in the source's text"))
        if src.text(key) is None:
            out.append(("INFO", p.name, "no text of the source, so its numbers were not checked"))
    return out, counts


GAP_REF = re.compile(r"\b([A-Za-z][\w-]*\d{2,4}[\w-]*):([A-Za-z]{1,3}\d+)\b")


def check_gaps(gaps_file: Path, notes: Path) -> list[tuple[str, str]]:
    """Every gap (a '## ' section) cites at least one fact, and every cited fact exists."""
    out = []
    if not Path(gaps_file).exists():
        return [("WARN", "no gap list yet (notes/gaps.md)")]
    src = Sources(Path("."), notes)
    section, cited = None, 0
    lines = Path(gaps_file).read_text(encoding="utf-8").splitlines()

    def close():
        if section and not cited:
            out.append(("FAIL", f"{section}: cites no fact (write key:ID, for example mirsky2018kitsune:K4)"))

    for i, line in enumerate(lines, 1):
        if line.startswith("## "):
            close()
            section, cited = line[3:].strip(), 0
            continue
        for key, fid in GAP_REF.findall(line):
            cited += 1
            facts = src.facts(key)
            if facts is None:
                out.append(("FAIL", f"line {i}: {key}:{fid}: there is no note notes/{key}.md"))
            elif fid not in {f["id"] for f in facts}:
                out.append(("FAIL", f"line {i}: {key}:{fid}: the note has no fact {fid}"))
    close()
    return out


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------
def short(s: str, n: int = 110) -> str:
    s = re.sub(r"\s+", " ", strip_markup(s)).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def draft_report(name: str, res: DraftResult, verbose: bool = False) -> list[str]:
    out = [f"# Claim check: {name}", ""]
    n_nums = sum(len(fs) for _, fs in res.checked)
    miss = res.missing
    out.append(f"{n_nums} numbers in {len(res.checked)} cited sentences and rows; "
               f"{n_nums - len(miss)} found in a cited source, {len(miss)} not found.")
    if res.runs:
        out.append(f"{res.runs} result(s) traced to recorded runs (RUN markers and result-table rows): "
                   f"`experiments.py check` compares them with the runs.")
    if miss:
        out += ["", "## Not found in any cited source (check these first)", ""]
        for u, f in miss:
            out.append(f"- line {u.line}: **{f.num.raw}** in “{short(u.text)}” "
                       f"(cites {', '.join(u.keys)})")
    if res.no_source:
        out += ["", "## Not checked: the cited sources have no text and no note", ""]
        for u, keys in res.no_source:
            out.append(f"- line {u.line}: “{short(u.text)}” (cites {', '.join(keys)})")
    if res.uncited:
        out += ["", "## Numbers in sentences without a citation (the thesis's own, or a citation is missing)", ""]
        for u, nums in res.uncited:
            out.append(f"- line {u.line}: {', '.join(n.raw for n in nums)} in “{short(u.text)}”")
    rounded = [(u, f) for u, fs in res.checked for f in fs if f.ok and f.rounded_from]
    if rounded:
        out += ["", "## Rounded (the source has more digits)", ""]
        for u, f in rounded:
            out.append(f"- line {u.line}: {f.num.raw} (the source: {f.rounded_from})")
    if verbose:
        out += ["", "## Found", ""]
        for u, fs in res.checked:
            for f in fs:
                if f.ok:
                    out.append(f"- line {u.line}: {f.num.raw}: {'; '.join(f.where[:3])}")
    out += ["", f"{res.no_numbers} cited sentences have no number: check those by reading them against "
                "the source.", ""]
    return out

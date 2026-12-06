"""Read a BibTeX file and format its entries for the report's reference list.

    py engine/bib.py BIBFILE [--keys k1,k2]       # print each entry as the report will show it

The .bib file is only read, never changed. The bib key stays the identifier
everywhere: a reference entry in Word carries the bookmark ref_<key>
(bookmark_name), so a citation always names its .bib entry.

Citation styles live in STYLES. Version 0.1 has IEEE only; the workspace's
`citation_style` (or the pack's) chooses one. CSL styles are planned.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import bibtexparser
from pylatexenc.latex2text import LatexNodes2Text

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
IEEE_MONTH = ["Jan.", "Feb.", "Mar.", "Apr.", "May", "Jun.", "Jul.", "Aug.", "Sep.", "Oct.", "Nov.", "Dec."]
BOOKMARK_PREFIX = "ref_"

_l2t = LatexNodes2Text(math_mode="verbatim", strict_latex_spaces=True)


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def tex(s: str | None) -> str:
    """LaTeX -> plain Unicode text (braces, \\_, \\#, ``quotes'', --), with
    typographic apostrophes."""
    if not s:
        return ""
    s = s.replace("``", "\u201c").replace("''", "\u201d")
    out = _l2t.latex_to_text(s)
    return typographic_apostrophes(re.sub(r"\s+", " ", out).strip())


URL_RE = re.compile(r"(https?://\S+|www\.\S+|doi\.org/\S+)")


def typographic_apostrophes(s: str) -> str:
    """Straight ' -> typographic: an apostrophe or a year elision becomes \u2019
    (O\u2019Brien, Doesn\u2019t, \u201926); a quote opening a word becomes \u2018.
    Only used for text fields, never for URLs, DOIs, eprints or keys; URL-like runs
    inside a text field are left untouched too."""
    if "'" not in s:
        return s
    parts = URL_RE.split(s)
    for i in range(0, len(parts), 2):  # even indices are the text between URLs
        t = parts[i]
        t = re.sub(r"'(?=\d)", "\u2019", t)
        t = re.sub(r"(?:(?<=^)|(?<=[\s(\[\u201c\u2014\u2013-]))'(?=\w)", "\u2018", t)
        parts[i] = t.replace("'", "\u2019")
    return "".join(parts)


def raw_url(s: str | None) -> str:
    if not s:
        return ""
    m = re.search(r"\\url\{([^}]*)\}", s)
    s = m.group(1) if m else s
    return s.replace("\\_", "_").replace("\\#", "#").replace("\\%", "%").replace("\\&", "&").strip()


def split_top(s: str, sep_re: str) -> list[str]:
    """Split on a regex only at brace depth 0."""
    parts, depth, last = [], 0, 0
    for m in re.finditer(r"[{}]|" + sep_re, s):
        t = m.group(0)
        if t == "{":
            depth += 1
        elif t == "}":
            depth -= 1
        elif depth == 0:
            parts.append(s[last:m.start()])
            last = m.end()
    parts.append(s[last:])
    return [p.strip() for p in parts if p.strip()]


def parse_names(raw: str) -> list[dict]:
    """'Doe, Jane and {Some Lab}' -> [{'last','first','middle'} | {'corporate'}]."""
    out = []
    for n in split_top(raw, r"\s+and\s+"):
        if n.startswith("{") and n.endswith("}"):
            out.append({"corporate": tex(n[1:-1])})
        elif "," in n:
            last, _, given = n.partition(",")
            g = tex(given).split()
            out.append({"last": tex(last), "first": g[0] if g else "", "middle": " ".join(g[1:])})
        else:
            w = tex(n).split()
            out.append({"last": w[-1], "first": w[0] if len(w) > 1 else "", "middle": " ".join(w[1:-1])})
    return out


def month_index(e: dict) -> int | None:
    m = (e.get("month") or "").strip().lower()[:3]
    if m in MONTHS:
        return MONTHS.index(m)
    if m.isdigit() and 1 <= int(m) <= 12:
        return int(m) - 1
    return None


def iso_date(s: str | None) -> tuple[int, int, int] | None:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s or "")
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def load(path: Path | str) -> dict[str, dict]:
    """{key: entry}. Each entry holds its lower-case fields plus key, type, names, kind."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"bibliography not found: {path}")
    lib = bibtexparser.parse_file(str(path))
    if lib.failed_blocks:
        raise SystemExit(f"{len(lib.failed_blocks)} bib blocks failed to parse in {path}")
    out = {}
    for ent in lib.entries:
        f = {k.lower(): v.value for k, v in ent.fields_dict.items()}
        e = {"key": ent.key, "type": ent.entry_type.lower(), **f}
        e["names"] = parse_names(f.get("author", "")) if f.get("author") else []
        e["kind"] = kind_of(e)
        out[ent.key] = e
    return out


def kind_of(e: dict) -> str:
    t = e["type"]
    if t in ("inproceedings", "conference"):
        return "conference"
    if t == "article":
        return "journal"
    if t in ("incollection", "inbook"):
        return "chapter"
    if t == "book":
        return "book"
    if t == "techreport":
        return "report"
    if t in ("phdthesis", "mastersthesis"):
        return "thesis"
    if t == "software":
        return "software"
    if t in ("misc", "online") and (e.get("archiveprefix", "").lower() == "arxiv"
                                    or "arxiv.org" in e.get("url", "")):
        return "arxiv"
    if t == "dataset":
        return "dataset"
    if t in ("online", "misc"):
        return "web"
    return "other"


def bookmark_name(key: str) -> str:
    """Word bookmark for a reference entry: letters, digits and _ only, at most 40 characters."""
    return (BOOKMARK_PREFIX + re.sub(r"[^A-Za-z0-9_]", "_", key))[:40]


# --------------------------------------------------------------------------
# IEEE
# --------------------------------------------------------------------------
def initials(given: str) -> str:
    out = []
    for tok in given.split():
        parts = tok.split("-")
        out.append("-".join(p[0] + "." for p in parts if p))
    return " ".join(out)


def ieee_name(n: dict) -> str:
    if "corporate" in n:
        return n["corporate"]
    ini = initials(" ".join(x for x in (n["first"], n["middle"]) if x))
    return f"{ini} {n['last']}".strip()


def ieee_authors(names: list[dict]) -> str:
    if not names:
        return ""
    if names[-1].get("last") == "others":  # BibTeX 'and others'
        return f"{ieee_name(names[0])} et al."
    if len(names) > 6:
        return f"{ieee_name(names[0])} et al."
    ns = [ieee_name(n) for n in names]
    if len(ns) == 1:
        return ns[0]
    if len(ns) == 2:
        return f"{ns[0]} and {ns[1]}"
    return ", ".join(ns[:-1]) + ", and " + ns[-1]


def ieee_date(e: dict, with_day: bool = True) -> str:
    d = iso_date(e.get("date"))
    if d and with_day:
        return f"{IEEE_MONTH[d[1] - 1]} {d[2]}, {d[0]}"
    y = e.get("year", "") or (str(d[0]) if d else "")
    mi = month_index(e) if e.get("month") else (d[1] - 1 if d else None)
    if not y:
        return "n.d."
    return f"{IEEE_MONTH[mi]} {y}" if mi is not None else y


def accessed(e: dict) -> str:
    d = iso_date(e.get("urldate"))
    return f" (accessed {IEEE_MONTH[d[1] - 1]} {d[2]}, {d[0]})" if d else ""


STATUS_RE = re.compile(r"^(Workshop paper|Under review at [^.,;]+|Technical report|Survey|Position paper|"
                       r"Preprint, under review)((?<=Workshop paper) \([^)]*\))?", re.I)


def status_note(e: dict) -> str:
    """A venue-status phrase at the start of the bib note ('Workshop paper',
    'Under review at ...'), kept so the reader sees a source's status."""
    m = STATUS_RE.match(tex(e.get("note")))
    return (m.group(1) + (m.group(2) or "")) if m else ""


def proc(booktitle: str) -> str:
    """IEEE: 'in Proc. <conference>'; 'Proceedings of the' (or Crossref's
    'Proceedings 2018 ...') is abbreviated."""
    b = re.sub(r"^Proceedings\s+(of\s+(the\s+)?)?", "Proc. ", booktitle)
    if b.startswith(("Proc.", "Advances", "Findings")) or b[:1].isdigit() or "Workshop" in b or "workshop" in b:
        return b
    return "Proc. " + b


def ordinal(s: str) -> str:
    """'2' -> '2nd' (IEEE writes editions as ordinals); other text unchanged."""
    if not s.isdigit():
        return s
    n = int(s)
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def ieee(e: dict) -> str:
    """The IEEE string. With no author (for example a web page), IEEE starts the
    reference with the title."""
    s = _ieee(e)
    if not e["names"] and s.startswith(", "):
        s = s[2:]
    return s


def _ieee(e: dict) -> str:
    A = ieee_authors(e["names"])
    T = tex(e.get("title"))
    url = raw_url(e.get("url"))
    doi = e.get("doi", "").strip()
    online = f" [Online]. Available: {url}" if url and not doi else ""
    tail_doi = f", doi: {doi}" if doi else ""
    st = status_note(e)
    st = f" {st}." if st else ""
    k = e["kind"]
    if k == "conference":
        parts = [f"in {proc(tex(e.get('booktitle')))}"]
        for fld in ("series", "publisher", "address"):
            if e.get(fld):
                parts.append(tex(e[fld]))
        if e.get("volume"):
            parts.append(f"vol. {e['volume']}")
        if e.get("number"):
            parts.append(f"no. {e['number']}")
        parts.append(ieee_date(e, with_day=False) if month_index(e) is not None else e.get("year", "n.d."))
        if e.get("pages"):
            parts.append(f"pp. {tex(e['pages'])}")
        return f"{A}, \u201c{T},\u201d {', '.join(parts)}{tail_doi}.{st}{online}"
    if k == "journal":
        parts = [tex(e.get("journal"))]
        if e.get("volume"):
            parts.append(f"vol. {e['volume']}")
        if e.get("number"):
            parts.append(f"no. {e['number']}")
        if e.get("pages"):
            pg = tex(e["pages"])
            if re.search(r"[-–]", pg):
                parts.append(f"pp. {pg}")
            else:  # one number: an article number (MDPI, IEEE Access, ...)
                parts.append(f"Art. no. {pg[4:].strip() if pg.lower().startswith('art.') else pg}")
        parts.append(ieee_date(e, with_day=False))
        return f"{A}, \u201c{T},\u201d {', '.join(parts)}{tail_doi}.{online}"
    if k == "book":
        ed = f", {ordinal(tex(e['edition']))} ed." if e.get("edition") else ""
        where = ": ".join(x for x in (tex(e.get("address")), tex(e.get("publisher"))) if x)
        series = f" ({tex(e['series'])})" if e.get("series") else ""
        tail = ", ".join(x for x in (where, e.get("year", "n.d.")) if x)
        return f"{A}, {T}{ed}{'' if ed else '.'} {tail}{series}{tail_doi}.{online}"
    if k == "chapter":
        eds = parse_names(e["editor"]) if e.get("editor") else []
        ed = f", {ieee_authors(eds)}, Ed{'s' if len(eds) > 1 else ''}." if eds else ""
        where = ": ".join(x for x in (tex(e.get("address")), tex(e.get("publisher"))) if x)
        parts = [x for x in (where, tex(e.get("series")), e.get("year", "n.d.")) if x]
        if e.get("pages"):
            parts.append(f"pp. {tex(e['pages'])}")
        return f"{A}, \u201c{T},\u201d in {tex(e.get('booktitle'))}{ed} {', '.join(parts)}{tail_doi}.{online}"
    if k == "report":
        parts = [tex(e.get("institution")) or tex(e.get("publisher")), tex(e.get("address"))]
        if e.get("number"):
            parts.append(f"Rep. {tex(e['number'])}")
        parts.append(ieee_date(e, with_day=False) if (e.get("year") or e.get("date")) else "n.d.")
        return f"{A}, \u201c{T},\u201d {', '.join(x for x in parts if x)}{tail_doi}.{online}"
    if k == "thesis":
        what = "Ph.D. dissertation" if e["type"] == "phdthesis" else "M.S. thesis"
        parts = [what, tex(e.get("school")), tex(e.get("address")), e.get("year", "n.d.")]
        return f"{A}, \u201c{T},\u201d {', '.join(x for x in parts if x)}{tail_doi}.{online}"
    if k == "arxiv":
        return f"{A}, \u201c{T},\u201d arXiv:{e.get('eprint', '')}, {ieee_date(e, with_day=False)}.{st}{online}"
    if k == "software":
        bits = ["GitHub repository" if "github.com" in url else "Software"]
        if e.get("version"):
            bits.append(f"version {tex(e['version'])}")
        bits.append(ieee_date(e))
        return f"{A}, \u201c{T},\u201d {', '.join(bits)}.{online}{accessed(e)}."
    if k == "dataset":
        repo = tex(e.get("publisher")) or tex(e.get("organization")) or tex(e.get("howpublished"))
        bits = [x for x in (repo, f"ver. {tex(e['version'])}" if e.get("version") else "",
                            ieee_date(e, with_day=False) if (e.get("year") or e.get("date")) else "n.d.") if x]
        where = f" doi: {doi}." if doi else (f" [Online]. Available: {url}" if url else "")
        return f"{A}, “{T},” {', '.join(bits)}. [Dataset].{where}{accessed(e) if not doi else ''}"
    if k == "web":
        site = tex(e.get("organization")) or tex(e.get("publisher")) or tex(e.get("howpublished"))
        site = "" if site.startswith("http") else site
        date = ieee_date(e) if (e.get("year") or e.get("date")) else "n.d."
        mid = ", ".join(x for x in (site, date) if x)
        if doi:
            return f"{A}, \u201c{T},\u201d {mid}{tail_doi}."
        end = "" if mid.endswith(".") else "."
        return f"{A}, \u201c{T},\u201d {mid}{end}{online}{accessed(e)}."
    return f"{A}, \u201c{T},\u201d {e.get('year', 'n.d.')}.{online}"


def ieee_italic(e: dict) -> str:
    """The part IEEE sets in italics: the journal or proceedings title."""
    if e["kind"] == "journal":
        return tex(e.get("journal"))
    if e["kind"] == "conference":
        return proc(tex(e.get("booktitle")))
    if e["kind"] == "book":
        return tex(e.get("title"))
    if e["kind"] == "chapter":
        return tex(e.get("booktitle"))
    return ""


# --------------------------------------------------------------------------
# Citation styles
# --------------------------------------------------------------------------
STYLES = {
    "ieee": {"format": ieee, "italic": ieee_italic, "group_sep": ", "},
}


def style(name: str) -> dict:
    try:
        return STYLES[name.lower()]
    except KeyError:
        raise SystemExit(f"citation style {name!r} is not supported yet (available: {', '.join(STYLES)})")


def format_entry(e: dict, style_name: str = "ieee") -> str:
    return style(style_name)["format"](e)


def italic_part(e: dict, style_name: str = "ieee") -> str:
    return style(style_name)["italic"](e)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bib", type=Path)
    ap.add_argument("--keys", help="comma-separated keys (default: all)")
    ap.add_argument("--style", default="ieee")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    entries = load(a.bib)
    sel = [entries[k.strip()] for k in a.keys.split(",")] if a.keys else list(entries.values())
    for e in sel:
        print(f"[{e['key']}] ({e['kind']}) {format_entry(e, a.style)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

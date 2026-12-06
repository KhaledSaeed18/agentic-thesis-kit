"""Text of the sources, for notes, the claim check and the overlap check.

`.cache/papers_text/<key>.txt` holds one source's text. Pages are separated
by a form feed (\\f), so a match can be traced to its page: page_of(text, i).
Text from Europe PMC's full-text XML has no pages; it keeps section titles.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

LIGATURES = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl", 0xFB05: "st", 0xFB06: "st"}
# Control characters inside a page's text become spaces. Some PDFs draw figures with
# glyphs that extract as control characters, form feeds among them, which would
# otherwise split one page into several and put every later page number off.
CONTROLS = {c: " " for c in [*range(32), 127] if c not in (9, 10)}
CLEAN = {**CONTROLS, **LIGATURES}
PAGE_BREAK = "\f"


def pdf_text(pdf: Path) -> str:
    """The PDF's text, pages separated by a form feed, ligatures expanded."""
    import pymupdf  # needs PyMuPDF; doctor installs it
    pymupdf.TOOLS.mupdf_display_errors(False)
    with pymupdf.open(pdf) as doc:
        if doc.needs_pass:
            raise ValueError("the PDF is password-protected")
        pages = [clean_page(page.get_text("text")) for page in doc]
    return PAGE_BREAK.join(pages)


def clean_page(text: str) -> str:
    """One page's text: ligatures expanded, and control characters (form feeds
    among them) made spaces, so the only form feeds are the page breaks."""
    return text.translate(CLEAN)


def jats_text(xml_text: str) -> str:
    """Plain text from JATS XML (Europe PMC's full text): title, abstract,
    then each section with its title. References are left out."""
    root = ET.fromstring(xml_text)

    def text_of(el) -> str:
        return re.sub(r"\s+", " ", "".join(el.itertext())).strip()

    out = []
    title = root.find(".//article-meta/title-group/article-title")
    if title is not None:
        out.append(text_of(title))
    for ab in root.findall(".//article-meta/abstract"):
        out.append("Abstract")
        out.extend(text_of(p) for p in ab.iter("p"))

    def walk(sec, depth=1):
        t = sec.find("title")
        if t is not None and text_of(t):
            out.append("#" * min(depth + 1, 4) + " " + text_of(t))
        for child in sec:
            if child.tag == "p":
                out.append(text_of(child))
            elif child.tag in ("table-wrap", "fig"):
                cap = child.find("caption")
                if cap is not None:
                    out.append(text_of(cap))
                tbl = child.find(".//table")
                if tbl is not None:
                    for tr in tbl.iter("tr"):
                        out.append(" | ".join(text_of(c) for c in tr if c.tag in ("td", "th")))
            elif child.tag == "sec":
                walk(child, depth + 1)
            elif child.tag == "list":
                out.extend("- " + text_of(li) for li in child.iter("list-item"))

    body = root.find(".//body")
    if body is not None:
        for sec in body:
            if sec.tag == "sec":
                walk(sec)
            elif sec.tag == "p":
                out.append(text_of(sec))
    return "\n".join(x for x in out if x).translate(LIGATURES) + "\n"


def page_of(text: str, pos: int) -> int | None:
    """The page (from 1) of a position in a text with form feeds, or None if the
    text has no pages."""
    if PAGE_BREAK not in text:
        return None
    return text.count(PAGE_BREAK, 0, pos) + 1


def first_pages(text: str, n: int = 2) -> str:
    return PAGE_BREAK.join(text.split(PAGE_BREAK)[:n])


def ids_in_text(text: str) -> list[tuple[str, str]]:
    """DOIs and arXiv IDs printed on a paper's first pages, most likely first."""
    from records import ARXIV_NEW, DOI_RE, norm_doi
    head = first_pages(text)
    found = []
    for m in DOI_RE.finditer(head):
        d = norm_doi(m.group(1))
        if ("doi", d) not in found and not d.startswith("10.48550/"):
            found.append(("doi", d))
    for m in re.finditer(r"arXiv:\s*(\d{4}\.\d{4,5})(v\d+)?", head, re.I):
        if ("arxiv", m.group(1)) not in found:
            found.append(("arxiv", m.group(1)))
    if not found:
        m = ARXIV_NEW.search(head)
        if m and re.search(r"arxiv", head, re.I):
            found.append(("arxiv", m.group(1)))
    return found

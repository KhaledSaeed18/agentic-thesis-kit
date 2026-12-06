"""The workspace's catalogue of sources: `sources/catalogue.csv` (D24).

One row per source the students considered, so the search can be repeated
and checked: what was found, what was kept, what was left out and why.

    status    candidate | included | excluded
    subject   the folder under sources/papers/ (a short slug: "detection", "datasets")
    why       why it was included or excluded, in one line
    checked   when and against what the bib entry was checked ("2026-12-06 Crossref")
    oa_pdf    the open-access PDF a service lists; oa_url its landing page
    pdf, text paths in the workspace, empty until fetched

The file is UTF-8 with a byte-order mark, so Excel opens it with the right
letters; Python and git read it as plain CSV.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

COLUMNS = ["key", "status", "subject", "year", "title", "authors", "venue", "kind", "doi", "arxiv", "openalex",
           "pmcid", "cited_by", "oa_pdf", "oa_url", "pdf", "text", "checked", "why", "added"]
STATUSES = ("candidate", "included", "excluded")


def slug(s: str) -> str:
    """A safe folder name: 'Intrusion detection' -> 'intrusion-detection'."""
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:40] or "general"


class Catalogue:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.rows: list[dict] = []
        if self.path.exists():
            with self.path.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    self.rows.append({c: (row.get(c) or "").strip() for c in COLUMNS})

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".csv.part")
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            for r in self.rows:
                w.writerow({c: r.get(c, "") for c in COLUMNS})
        tmp.replace(self.path)

    def find(self, key: str = "", doi: str = "", arxiv: str = "", openalex: str = "") -> dict | None:
        for r in self.rows:
            if (key and r["key"] == key) or (doi and r["doi"] and r["doi"].lower() == doi.lower()) \
                    or (arxiv and r["arxiv"] == arxiv) or (openalex and r["openalex"] == openalex):
                return r
        return None

    def upsert(self, values: dict) -> dict:
        """Update the row with the same key, DOI, arXiv ID or OpenAlex ID, or add
        one. Empty values never overwrite a filled cell."""
        row = self.find(values.get("key", ""), values.get("doi", ""), values.get("arxiv", ""),
                        values.get("openalex", ""))
        if row is None:
            row = {c: "" for c in COLUMNS}
            self.rows.append(row)
        for c in COLUMNS:
            v = values.get(c)
            if v not in (None, ""):
                row[c] = str(v)
        return row

    def count(self) -> dict[str, int]:
        out = {s: 0 for s in STATUSES}
        for r in self.rows:
            out[r["status"]] = out.get(r["status"], 0) + 1
        return out

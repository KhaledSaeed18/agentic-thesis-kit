"""Topic ideas and the proposal: the engine of the ideate and proposal skills.

Run it inside a workspace (the folder with thesis.yaml), with `py` on Windows:

  new "TITLE" [--interest TEXT]  add a candidate's skeleton to ideas/candidates.md (the file is
                                 made if it is missing; nothing is ever overwritten)
  summary ID                     make candidate ID's one-page summary, ideas/<slug>.md
  choose ID                      record the students' choice: the top of candidates.md and a
                                 dated line in log/CHANGELOG.md
  proposal [--title TEXT]        make drafts/proposal.md in the pack's sections (never overwrites)
  refs FILE [--write]            the reference list of a Markdown file's [@key] citations, from the
                                 bib (or the catalogue, for papers that are only candidates);
                                 --write puts it under the file's "## References"
  check                          check the candidates, the summaries and the proposal (never edits)

The sections, the checks and the shortlist come from the pack (`topic:` and
`proposal:` in pack.yaml), never from this file; the defaults below are for a
pack that has none (D29-D33). Exit status: 0 done, 1 something to check
(listed), 2 the command could not run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalogue as catmod  # noqa: E402
import records as rec  # noqa: E402

TODAY = dt.date.today()
FILL = "(fill in)"
FIELDS = ["Problem", "Method", "Data", "Baseline", "Gap", "Feasibility", "Novelty searches"]
SCORES = ("met", "unclear", "not met")
DEFAULT_TOPIC = {
    "checks": ["A clear problem", "Data, a simulator or hardware is available", "A clear baseline to compare against",
               "A gap named in recent papers", "Doable in the time the program gives"],
    "shortlist": 3,
    "summary": ["Problem", "Gap", "Method", "Data", "Preliminary approach"],
    "most_cited": {"count": 10, "years": 5},
}
DEFAULT_PROPOSAL = ["Problem and motivation", "Objectives and research questions", "Related work and the gap",
                    "Method and preliminary design", "Data, baseline and evaluation", "Plan", "Risks", "References"]
ONE_PAGE_WORDS = 550          # a one-page summary's sections, without its paper list and references

CITE = re.compile(r"\[@([^\]\s,;]+)\]")
DOI = re.compile(r"\b10\.\d{4,9}/[^\s\]\)>,;\"'“”`]+", re.I)
ARXIV = re.compile(r"\barXiv:\s?(\d{4}\.\d{4,5})(?:v\d+)?", re.I)
OPENALEX = re.compile(r"\bW\d{7,}\b")
CANDIDATE = re.compile(r"^## (C\d+)\.\s+(.+?)\s*$")
FIELD = re.compile(r"^\s*[-*]\s+\*\*(.+?):\*\*\s*(.*)$")
HEADING2 = re.compile(r"^##\s+(?:\d+(?:\.\d+)*\.?\s+)?(.+?)\s*$")
REFS_HEADING = re.compile(r"^##\s+(?:\d+(?:\.\d+)*\.?\s+)?References\s*$", re.I)
END = re.compile(r"^## (Abbreviations used|Changes|Notes|Carried forward|Promises this chapter makes)\b")
COMMENT = re.compile(r"<!--.*?-->", re.S)
RQ = re.compile(r"\bRQ\s?(\d+)\b")
AUTHORS = re.compile(r"\[AUTHORS:")
# Claims a search cannot support (D30). Titles in quotation marks and code are skipped.
NOVEL = re.compile(r"\b(novel|first to|for the first time|no one has|nobody has|never been|has not been "
                   r"(?:studied|done|explored|addressed)|unexplored|unstudied|untouched)\b", re.I)


def norm(s: str) -> str:
    """Compare names and checks without case, punctuation or spacing."""
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


SLUG_TAIL = {"a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}


def file_slug(title: str, limit: int = 60) -> str:
    """A file name from a title, cut at a word: 'lightweight-intrusion-detection'."""
    s = re.sub(r"[^a-z0-9]+", "-", rec.ascii_fold(title or "").lower()).strip("-") or "candidate"
    if len(s) > limit:
        s = s[:limit + 1].rsplit("-", 1)[0] if "-" in s[:limit + 1] else s[:limit]
        words = s.split("-")        # a cut title should not end in "-from" or "-of-a"
        while len(words) > 1 and words[-1] in SLUG_TAIL:
            words.pop()
        s = "-".join(words)
    return s


def filled(value: str) -> bool:
    v = COMMENT.sub("", value or "").strip()
    return bool(v) and FILL not in v


def words_of(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][\w'’.-]*", COMMENT.sub("", text)))


def plain_for_claims(text: str) -> str:
    """Text where a 'novel' claim would be the writer's: no comments, code,
    quotations (titles) or citation keys."""
    text = COMMENT.sub(" ", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"“[^”]*”|\"[^\"]*\"", " ", text)
    return CITE.sub(" ", text)


# --------------------------------------------------------------------------
# Reading the files
# --------------------------------------------------------------------------
@dataclass
class Candidate:
    id: str
    title: str
    line: int
    fields: dict = field(default_factory=dict)        # {name as written: value}
    checks: list = field(default_factory=list)        # [(check, score, evidence, line)]
    text: str = ""

    def get(self, name: str) -> str | None:
        for k, v in self.fields.items():
            if norm(k) == norm(name):
                return v
        return None


@dataclass
class Ideas:
    header: dict
    candidates: list
    sections: dict                                     # other '## ' sections: {title: text}
    lines: list

    def find(self, cid: str) -> Candidate | None:
        return next((c for c in self.candidates if c.id.upper() == cid.upper()), None)

    @property
    def chosen(self) -> str:
        v = next((v for k, v in self.header.items() if norm(k) == "chosen"), "")
        m = re.search(r"\bC\d+\b", v or "")
        return m.group(0) if m else ""


def parse_ideas(text: str) -> Ideas:
    lines = text.splitlines()
    header, cands, sections = {}, [], {}
    cur: Candidate | None = None
    other: str | None = None
    last_field = None
    in_table = False
    for i, raw in enumerate(lines, 1):
        m = CANDIDATE.match(raw)
        if m:
            cur, other, last_field = Candidate(m.group(1).upper(), m.group(2), i), None, None
            cands.append(cur)
            continue
        if raw.startswith("## "):
            cur, last_field = None, None
            other = raw[3:].strip()
            sections[other] = ""
            continue
        if other is not None:
            sections[other] += raw + "\n"
            continue
        target = cur.fields if cur else header
        if cur:
            cur.text += raw + "\n"
        fm = FIELD.match(raw)
        if fm:
            last_field = fm.group(1).strip()
            target[last_field] = fm.group(2).strip()
            in_table = False
            continue
        s = raw.strip()
        if s.startswith("|"):
            last_field = None
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
            if cur is None:
                continue
            if [norm(c) for c in cells[:2]] == ["check", "score"]:
                in_table = True
                continue
            if in_table and not all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                cells += [""] * (3 - len(cells))
                cur.checks.append((cells[0], cells[1], " | ".join(cells[2:]).strip(), i))
            continue
        in_table = False
        if not s:
            last_field = None
            continue
        if last_field and not s.startswith("#"):
            target[last_field] = (target[last_field] + " " + s).strip()
    return Ideas(header, cands, sections, lines)


def sections_of(text: str) -> tuple[str, dict, list]:
    """(the '# ' title, {'## ' heading: body}, headings in order) of a Markdown file."""
    title, secs, order, cur = "", {}, [], None
    for raw in text.splitlines():
        if raw.startswith("# ") and not title:
            title = raw[2:].strip()
            continue
        m = HEADING2.match(raw) if raw.startswith("## ") else None
        if m:
            cur = m.group(1).strip()
            order.append(cur)
            secs[cur] = ""
            continue
        if cur is not None:
            secs[cur] += raw + "\n"
    return title, secs, order


def section_named(secs: dict, name: str) -> str | None:
    for k, v in secs.items():
        if norm(k) == norm(name):
            return v
    return None


def cited_keys(text: str) -> list[str]:
    """[@key] citations in order of first appearance, outside comments and outside
    the reference list itself."""
    out, in_refs = [], False
    for raw in COMMENT.sub("", text).splitlines():
        if raw.startswith("## "):
            in_refs = bool(REFS_HEADING.match(raw))
            if END.match(raw):
                in_refs = False
            continue
        if in_refs:
            continue
        for k in CITE.findall(raw):
            if k not in out:
                out.append(k)
    return out


def without_refs(text: str) -> str:
    """The text without its '## References' section (generated from the bib)."""
    out, inside = [], False
    for raw in text.splitlines():
        if raw.startswith("## "):
            inside = bool(REFS_HEADING.match(raw))
        if not inside:
            out.append(raw)
    return "\n".join(out)


def refs_section_keys(text: str) -> list[str] | None:
    """The keys listed under '## References', or None if there is no such section."""
    found, keys, inside = False, [], False
    for raw in COMMENT.sub("", text).splitlines():
        if raw.startswith("## "):
            inside = bool(REFS_HEADING.match(raw))
            found = found or inside
            continue
        if inside:
            keys += [k for k in CITE.findall(raw) if k not in keys]
    return keys if found else None


def novelty_runs(text: str) -> list[str]:
    """The searches a Novelty searches field names, normalised: each span in backticks, but
    not an option (`--in titles`); a whole command (`lit.py search "WORDS" --sort cited`)
    names its words."""
    runs = []
    for s in re.findall(r"`([^`]+)`", text):
        s = s.strip()
        m = re.search(r"\bsearch\s+[\"“]([^\"”]+)[\"”]", s)
        if m:
            s = m.group(1)
        elif s.startswith("-"):
            continue
        runs.append(" ".join(s.lower().split()))
    return runs


def searches_logged(path: Path) -> set[str]:
    """The words of every search in sources/searches.md, normalised."""
    if not path.exists():
        return set()
    out = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(cells) >= 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[0]):
            out.add(" ".join(cells[1].replace("\\|", "|").lower().split()))
    return out


# --------------------------------------------------------------------------
# The workspace
# --------------------------------------------------------------------------
class Workspace:
    def __init__(self, root: Path, paths: dict, pack: dict, out=print):
        self.root, self.paths, self.pack, self.out = Path(root), paths, pack or {}, out
        self.ideas_dir = paths.get("ideas") or (self.root / "ideas")
        self.cand_file = self.ideas_dir / "candidates.md"
        self.proposal_file = paths["drafts"] / "proposal.md"

    # -------------------------------------------------- pack settings
    def topic(self, key: str):
        t = self.pack.get("topic") or {}
        v = t.get(key)
        return DEFAULT_TOPIC[key] if v in (None, [], {}) else v

    def proposal_sections(self) -> list[str]:
        return list((self.pack.get("proposal") or {}).get("sections") or DEFAULT_PROPOSAL)

    def most_cited(self) -> tuple[int, int, int]:
        mc = self.topic("most_cited") or {}
        count, years = int(mc.get("count", 10)), int(mc.get("years", 5))
        return count, TODAY.year - years + 1, TODAY.year

    # -------------------------------------------------- helpers
    def rel(self, p: Path) -> str:
        try:
            return Path(p).resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return str(p)

    def bib(self) -> dict:
        import bib
        p = self.paths["bib"]
        return bib.load(p) if p.exists() else {}

    def catalogue(self) -> catmod.Catalogue:
        return catmod.Catalogue(self.paths["catalogue"])

    def read_ideas(self) -> Ideas | None:
        return parse_ideas(self.cand_file.read_text(encoding="utf-8")) if self.cand_file.exists() else None

    def summaries(self) -> list[Path]:
        if not self.ideas_dir.exists():
            return []
        return sorted(p for p in self.ideas_dir.glob("*.md") if p.name.lower() not in ("candidates.md", "readme.md"))

    def log(self, line: str) -> None:
        p = self.paths["log"] / "CHANGELOG.md"
        text = p.read_text(encoding="utf-8") if p.exists() else "# Changelog\n"
        heads = re.findall(r"(?m)^## (\d{4}-\d{2}-\d{2})\s*$", text)
        text = text.rstrip("\n") + "\n"
        if not heads or heads[-1] != TODAY.isoformat():
            text += f"\n## {TODAY.isoformat()}\n\n"
        text += f"- {line}\n"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")

    # -------------------------------------------------- new
    def new(self, title: str, interest: str = "") -> int:
        title = " ".join(title.split())
        if not title:
            raise ValueError("give the candidate a title")
        if not self.cand_file.exists():
            self.ideas_dir.mkdir(parents=True, exist_ok=True)
            self.cand_file.write_text(CANDIDATES_HEAD.format(interest=interest or FILL), encoding="utf-8",
                                      newline="\n")
            self.out(f"made {self.rel(self.cand_file)}")
        elif interest:
            self.out("note: the file exists, so --interest was not used: edit its 'Domain or interest' line")
        ideas = self.read_ideas()
        if any(norm(c.title) == norm(title) for c in ideas.candidates):
            self.out(f"!! a candidate with this title is already in {self.rel(self.cand_file)}: nothing added")
            return 1
        n = max([int(c.id[1:]) for c in ideas.candidates] + [0]) + 1
        rows = "\n".join(f"| {c} | (met, unclear or not met) | {FILL} |" for c in self.topic("checks"))
        block = CANDIDATE_BLOCK.format(id=f"C{n}", title=title, fill=FILL, rows=rows)
        lines = self.cand_file.read_text(encoding="utf-8").splitlines()
        at = next((i for i, ln in enumerate(lines) if ln.startswith("## ") and not CANDIDATE.match(ln)), None)
        if at is None:
            text = "\n".join(lines).rstrip("\n") + "\n\n" + block
        else:
            text = "\n".join(lines[:at]).rstrip("\n") + "\n\n" + block + "\n" + "\n".join(lines[at:]) + "\n"
        self.cand_file.write_text(text, encoding="utf-8", newline="\n")
        self.out(f"added C{n}. {title} to {self.rel(self.cand_file)}: fill in its fields, and score each check "
                 "with its evidence")
        return 0

    # -------------------------------------------------- summary
    def summary(self, cid: str) -> int:
        ideas = self.read_ideas()
        c = ideas.find(cid) if ideas else None
        if c is None:
            self.out(f"!! there is no candidate {cid} in {self.rel(self.cand_file)}")
            return 1
        for p in self.summaries():
            if re.search(rf"\bCandidate {c.id}\b", p.read_text(encoding="utf-8")):
                self.out(f"{self.rel(p)} is already {c.id}'s summary: nothing changed")
                return 0
        p = self.ideas_dir / f"{file_slug(c.title)}.md"
        if p.exists():
            self.out(f"{self.rel(p)} exists: nothing changed")
            return 0
        count, y0, y1 = self.most_cited()
        body = "\n".join(f"## {s}\n\n{FILL}\n" for s in self.topic("summary"))
        p.write_text(SUMMARY.format(title=c.title, id=c.id, body=body, count=count, y0=y0, y1=y1,
                                    rel=self.rel(p)), encoding="utf-8", newline="\n")
        self.out(f"made {self.rel(p)}: fill in each section from {c.id}, and keep them to one page")
        if count:
            self.out(f"its paper list: lit.py search \"WORDS\" --years {y0}-{y1} --sort cited -n {count}, then "
                     f"lit.py add ID [ID ...] --candidate --why \"{c.id}: one of the most cited, {y0}-{y1}\"")
        return 0

    # -------------------------------------------------- choose
    def choose(self, cid: str) -> int:
        ideas = self.read_ideas()
        c = ideas.find(cid) if ideas else None
        if c is None:
            self.out(f"!! there is no candidate {cid} in {self.rel(self.cand_file)}")
            return 1
        value = f"{c.id}, {c.title} ({TODAY.isoformat()})"
        lines = ideas.lines
        at = next((i for i, ln in enumerate(lines) if (m := FIELD.match(ln)) and norm(m.group(1)) == "chosen"
                   and i < (ideas.candidates[0].line - 1 if ideas.candidates else len(lines))), None)
        if at is not None:
            lines[at] = f"- **Chosen:** {value}"
        else:
            first = next((i for i, ln in enumerate(lines) if ln.startswith("## ")), len(lines))
            lines.insert(first, f"- **Chosen:** {value}\n")
        self.cand_file.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        self.log(f"Topic chosen by the students: {c.id}, {c.title} (`{self.rel(self.cand_file)}`).")
        self.out(f"recorded the choice: {value}, in {self.rel(self.cand_file)} and log/CHANGELOG.md")
        flagged = [chk for chk, score, _, _ in c.checks if norm(score) == "not met"]
        if flagged:
            self.out(f"note: {c.id} does not meet: {'; '.join(flagged)}. Confirm it with the supervisor.")
        return 0

    # -------------------------------------------------- proposal
    def proposal(self, title: str = "") -> int:
        p = self.proposal_file
        if p.exists():
            self.out(f"{self.rel(p)} exists: nothing changed")
            return 0
        ideas = self.read_ideas()
        chosen = ideas.find(ideas.chosen) if ideas and ideas.chosen else None
        title = title or (chosen.title if chosen else "")
        note = (self.pack.get("proposal") or {}).get("note") or ""
        secs = []
        for s in self.proposal_sections():
            if norm(s) == "references":
                secs.append(f"## {s}\n\n<!-- made by ideas.py refs {self.rel(p)} --write; never typed -->\n")
            else:
                secs.append(f"## {s}\n\n{FILL}\n")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(PROPOSAL.format(title=title or FILL, note=(note + "\n") if note else "",
                                     chosen=f"Topic: candidate {chosen.id} in ideas/candidates.md.\n" if chosen else "",
                                     body="\n".join(secs), today=TODAY.isoformat()),
                     encoding="utf-8", newline="\n")
        self.out(f"made {self.rel(p)} with {len(secs)} sections" + (f", from {chosen.id}" if chosen else
                                                                     ": no candidate is chosen yet"))
        return 0

    # -------------------------------------------------- refs
    def render(self, key: str, entries: dict, cat: catmod.Catalogue) -> str | None:
        import bib
        if key in entries:
            return bib.format_entry(entries[key])
        row = cat.find(key=key)
        if row is None:
            return None
        names = [rec.drop_title(a) for a in row["authors"].split(";") if a.strip()]   # older rows kept "Dr."
        if not names:
            who = "(no authors)"
        elif len(names) == 1:
            who = names[0]
        else:                         # "White and Legg"; "Mirsky, Doitshman, Elovici et al."
            joint = ", " if names[-1].endswith("et al.") else " and "
            who = ", ".join(names[:-1]) + joint + names[-1]
        ident = f" doi: {row['doi']}." if row["doi"] else (f" arXiv: {row['arxiv']}." if row["arxiv"] else "")
        venue = f" {row['venue']}," if row["venue"] else ""
        return f"{who}, “{row['title']},”{venue} {row['year']}.{ident}".replace(" ,", ",")

    def refs(self, file: Path, write: bool = False) -> int:
        import workspace
        file = workspace.file_arg(file, self.root).absolute()
        if not file.exists():
            self.out(f"!! no file {file}")
            return 2
        text = file.read_text(encoding="utf-8")
        keys = cited_keys(text)
        entries, cat = self.bib(), self.catalogue()
        lines, missing = [], []
        for k in keys:
            r = self.render(k, entries, cat)
            if r is None:
                missing.append(k)
                lines.append(f"- [@{k}] (not in the bib or the catalogue: add it with lit.py add)")
            else:
                lines.append(f"- [@{k}] {r}")
        if not write:
            for ln in lines or ["(no [@key] citations)"]:
                self.out(ln)
        else:
            new = replace_refs(text, lines)
            if new != text:
                file.write_text(new, encoding="utf-8", newline="\n")
            self.out(f"{self.rel(file)}: {len(keys)} references written under '## References'")
        for k in missing:
            self.out(f"!! {k}: not in the bib or the catalogue")
        return 1 if missing else 0

    # -------------------------------------------------- check
    def check(self) -> int:
        found: list[tuple[str, str, str]] = []          # (level, where, message)
        ideas = self.read_ideas()
        cat, entries = self.catalogue(), self.bib()
        logged = searches_logged(self.paths["searches"])
        if ideas is None:
            found.append(("INFO", "ideas", f"no {self.rel(self.cand_file)} yet (ideas.py new makes it)"))
        else:
            found += self.check_candidates(ideas, cat, logged)
            found += self.check_summaries(ideas, cat, entries)
        if self.proposal_file.exists():
            found += self.check_proposal(entries, cat)
        elif ideas is None:
            self.out(f"nothing to check: no {self.rel(self.cand_file)} and no {self.rel(self.proposal_file)}")
            return 1
        lines = [f"# Ideas and proposal check, {TODAY.isoformat()}", ""]
        for level, where, msg in found:
            self.out(f"  {level:<4} {where}: {msg}")
            lines.append(f"- **{level}** {where}: {msg}")
        bad = any(f[0] == "FAIL" for f in found)
        warn = any(f[0] == "WARN" for f in found)
        result = "FAIL" if bad else "WARN" if warn else "PASS"
        self.out(f"RESULT: {result}")
        lines += ["", f"RESULT: {result}", ""]
        d = self.paths["cache"] / "audit"
        d.mkdir(parents=True, exist_ok=True)
        rep = d / f"ideas_{TODAY.isoformat()}.md"
        rep.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        self.out(f"report: {self.rel(rep)}")
        return 1 if bad or warn else 0

    def named_papers(self, text: str, cat: catmod.Catalogue, where: str) -> list[tuple[str, str, str]]:
        """Every paper a text names must be in the catalogue (D30)."""
        out = []
        text = without_refs(COMMENT.sub(" ", text))
        for k in dict.fromkeys(CITE.findall(text)):
            if not cat.find(key=k):
                out.append(("FAIL", where, f"[@{k}] is not in the catalogue: find it with lit.py search and add "
                                           "it with lit.py add ID --candidate"))
        for d in dict.fromkeys(rec.norm_doi(x.rstrip(".")) for x in DOI.findall(text)):
            if d and not cat.find(doi=d):
                out.append(("FAIL", where, f"DOI {d} is not in the catalogue: add it with lit.py add {d} "
                                           "--candidate"))
        for a in dict.fromkeys(ARXIV.findall(text)):
            if not cat.find(arxiv=a):
                out.append(("FAIL", where, f"arXiv:{a} is not in the catalogue: add it with lit.py add arXiv:{a} "
                                           "--candidate"))
        for w in dict.fromkeys(OPENALEX.findall(text)):
            if not cat.find(openalex=w):
                out.append(("FAIL", where, f"{w} is not in the catalogue: add it with lit.py add {w} --candidate"))
        return out

    def novel_words(self, text: str, where: str) -> list[tuple[str, str, str]]:
        hits = sorted({m.group(0).lower() for m in NOVEL.finditer(plain_for_claims(without_refs(text)))})
        if hits:
            return [("WARN", where, f"says {', '.join(repr(h) for h in hits)}: a search cannot show that; say "
                                    "which searches found no such work, and their limits (D30)")]
        return []

    def check_candidates(self, ideas: Ideas, cat, logged: set) -> list:
        out = []
        f = self.rel(self.cand_file)
        if not ideas.candidates:
            return [("FAIL", f, "no candidate (a '## C1. Title' section): add one with ideas.py new")]
        interest = next((v for k, v in ideas.header.items() if norm(k) == "domain or interest"), None)
        if not filled(interest or ""):
            out.append(("WARN", f, "the header's 'Domain or interest' line is not filled in"))
        n = len(ideas.candidates)
        chosen = ideas.chosen
        if n > 5:
            out.append(("WARN", f, f"{n} candidates: cut them to three to five"))
        elif n < 3 and not chosen:
            out.append(("WARN", f, f"{n} candidate{'s' if n > 1 else ''}: ideate keeps three to five"))
        seen = set()
        for c in ideas.candidates:
            where = f"{f} {c.id}"
            if c.id in seen:
                out.append(("FAIL", where, f"the ID {c.id} is used twice"))
            seen.add(c.id)
            absent = [name for name in FIELDS if c.get(name) is None]
            empty = [name for name in FIELDS if c.get(name) is not None and not filled(c.get(name))]
            if absent:
                out.append(("FAIL", where, f"no field {', '.join(repr(n) for n in absent)}"))
            if empty:
                out.append(("FAIL", where, f"not filled in: {', '.join(empty)}"))
            gap = c.get("Gap") or ""
            if filled(gap) and not (CITE.search(gap) or DOI.search(gap) or ARXIV.search(gap)):
                out.append(("FAIL", where, "the gap names no source: cite the papers it rests on as [@key]"))
            base = c.get("Baseline") or ""
            if filled(base) and not (CITE.search(base) or DOI.search(base) or ARXIV.search(base)):
                out.append(("WARN", where, "the baseline names no paper or tool"))
            nov = c.get("Novelty searches") or ""
            if filled(nov):
                runs = novelty_runs(nov)
                if not runs:
                    out.append(("FAIL", where, "the novelty searches name no search: write each one's words in "
                                               "backticks, as lit.py search ran it"))
                for s in runs:
                    if s not in logged:
                        out.append(("FAIL", where, f"the search `{s}` is not in sources/searches.md: run it with "
                                                   "lit.py search, which logs it"))
                if len(runs) == 1:
                    out.append(("WARN", where, "one novelty search: run two or three (the most cited, the most "
                                               "recent, other words)"))
            # the pack's checks
            rows = {norm(chk): (chk, score, ev, line) for chk, score, ev, line in c.checks}
            want = [str(x) for x in self.topic("checks")]
            unscored, no_evidence = [], []
            for chk in want:
                row = rows.get(norm(chk))
                if row is None:
                    out.append(("FAIL", where, f"the check '{chk}' has no row in its table"))
                    continue
                _, score, ev, line = row
                if norm(score) not in SCORES:
                    unscored.append(f"'{chk}' (line {line})")
                if not filled(ev):
                    no_evidence.append(f"'{chk}' (line {line})")
            if unscored:
                out.append(("FAIL", where, f"not scored met, unclear or not met: {', '.join(unscored)}"))
            if no_evidence:
                out.append(("FAIL", where, f"no evidence: {', '.join(no_evidence)}"))
            extra = [row[0] for k, row in rows.items() if k not in {norm(x) for x in want}]
            if extra:
                out.append(("WARN", where, f"rows that are not the pack's checks: {'; '.join(extra)}"))
            notmet = [row[0] for row in rows.values() if norm(row[1]) == "not met"]
            if notmet:
                out.append(("INFO", where, f"flagged, does not meet: {'; '.join(notmet)}"))
            out += self.named_papers(c.text, cat, where)
            out += self.novel_words(c.text, where)
        if n > 1:
            rank = next((v for k, v in ideas.sections.items() if norm(k) == "ranking"), None)
            if rank is None:
                out.append(("WARN", f, "no '## Ranking' section: rank the candidates and say why"))
            else:
                missing = [c.id for c in ideas.candidates if not re.search(rf"\b{c.id}\b", rank)]
                if missing:
                    out.append(("WARN", f, f"the ranking leaves out {', '.join(missing)}"))
        if chosen:
            c = ideas.find(chosen)
            if c is None:
                out.append(("FAIL", f, f"the chosen candidate {chosen} does not exist"))
            else:
                notmet = [chk for chk, score, _, _ in c.checks if norm(score) == "not met"]
                if notmet:
                    out.append(("WARN", f, f"the chosen {c.id} does not meet: {'; '.join(notmet)} (confirm it with "
                                           "the supervisor)"))
                out.append(("INFO", f, f"chosen by the students: {c.id}, {c.title}"))
        else:
            out.append(("INFO", f, "no candidate chosen yet (the students choose; then ideas.py choose ID)"))
        return out

    def check_summaries(self, ideas: Ideas, cat, entries: dict) -> list:
        out = []
        files = self.summaries()
        shortlist = int(self.topic("shortlist"))
        if len(files) > shortlist:
            out.append(("WARN", self.rel(self.ideas_dir), f"{len(files)} summaries: the pack asks for "
                                                          f"{shortlist}"))
        count, y0, y1 = self.most_cited()
        whose: dict[str, str] = {}
        for p in files:
            where = self.rel(p)
            text = p.read_text(encoding="utf-8")
            title, secs, _ = sections_of(text)
            m = re.search(r"\bCandidate (C\d+)\b", text)
            if not m:
                out.append(("FAIL", where, "names no candidate: its second line says 'Candidate C1 in "
                                           "candidates.md'"))
            elif ideas.find(m.group(1)) is None:
                out.append(("FAIL", where, f"{m.group(1)} is not in candidates.md"))
            else:
                if m.group(1) in whose:
                    out.append(("WARN", where, f"{m.group(1)} already has a summary, {whose[m.group(1)]}"))
                whose[m.group(1)] = where
            if not filled(title):
                out.append(("FAIL", where, "no title (a '# ' line)"))
            body_words, absent, empty = 0, [], []
            for s in self.topic("summary"):
                body = section_named(secs, s)
                if body is None:
                    absent.append(f"'## {s}'")
                elif not filled(body):
                    empty.append(s)
                else:
                    body_words += words_of(body)
            if absent:
                out.append(("FAIL", where, f"no section {', '.join(absent)}"))
            if empty:
                out.append(("FAIL", where, f"not filled in: {', '.join(empty)}"))
            if body_words > ONE_PAGE_WORDS:
                out.append(("WARN", where, f"{body_words} words in its sections: more than one page "
                                           f"(about {ONE_PAGE_WORDS})"))
            if count:
                mc = next((v for k, v in secs.items() if norm(k).startswith("most cited")), None)
                if mc is None:
                    out.append(("FAIL", where, f"no '## Most cited papers, {y0}–{y1}' section"))
                else:
                    n = len(set(CITE.findall(COMMENT.sub("", mc))))
                    if n < count:
                        out.append(("WARN", where, f"lists {n} of the {count} most cited papers asked for "
                                                   f"(fewer is fine if the search found fewer on the topic: say so)"))
            out += self.named_papers(text, cat, where)
            out += self.refs_match(text, where)
            out += self.novel_words(text, where)
        return out

    def refs_match(self, text: str, where: str) -> list:
        cited = cited_keys(text)
        listed = refs_section_keys(text)
        if not cited:
            return []
        if listed is None:
            return [("FAIL", where, f"no '## References' section: run ideas.py refs {where} --write")]
        if listed != cited:
            return [("FAIL", where, f"the reference list does not match the citations: run ideas.py refs {where} "
                                    "--write")]
        return []

    def check_proposal(self, entries: dict, cat) -> list:
        out = []
        p = self.proposal_file
        where = self.rel(p)
        text = p.read_text(encoding="utf-8")
        title, secs, order = sections_of(text)
        if not filled(title):
            out.append(("FAIL", where, "no title (the '# ' line)"))
        for s in self.proposal_sections():
            body = section_named(secs, s)
            if body is None:
                out.append(("WARN", where, f"no '## {s}' section (the pack's default: if the supervisor gave "
                                           "another format, follow it)"))
            elif norm(s) != "references" and not filled(body):
                out.append(("FAIL", where, f"'## {s}' is not written yet"))
        for s, body in secs.items():
            if FILL in body and not any(norm(s) == norm(x) for x in self.proposal_sections()):
                out.append(("FAIL", where, f"'## {s}' is not written yet"))
        rqs = sorted({int(n) for n in RQ.findall(COMMENT.sub("", text))})
        if not 2 <= len(rqs) <= 4:
            out.append(("WARN", where, f"{len(rqs)} research questions (RQ1, RQ2, ...): agree two to four"))
        for k in cited_keys(text):
            if k not in entries:
                row = cat.find(key=k)
                hint = (f"include it: lit.py add {k} --subject S --why W" if row else
                        "find it with lit.py search and add it with lit.py add")
                out.append(("FAIL", where, f"[@{k}] is not in the bib: {hint}"))
        out += self.refs_match(text, where)
        out += self.novel_words(text, where)
        n_auth = len(AUTHORS.findall(COMMENT.sub("", text)))
        if n_auth:
            out.append(("INFO", where, f"{n_auth} [AUTHORS: ...] places for the students to fill"))
        return out

    # -------------------------------------------------- status
    def status_lines(self) -> list[str]:
        out = []
        ideas = self.read_ideas()
        if ideas is not None:
            chosen = ideas.find(ideas.chosen) if ideas.chosen else None
            n, s = len(ideas.candidates), len(self.summaries())
            out.append(f"ideas: {n} candidate{'' if n == 1 else 's'}, {s} summar{'y' if s == 1 else 'ies'}, "
                       + (f"chosen {chosen.id} ({chosen.title})" if chosen else "none chosen yet"))
        if self.proposal_file.exists():
            text = self.proposal_file.read_text(encoding="utf-8")
            _, secs, _ = sections_of(text)
            todo = [s for s, b in secs.items() if FILL in b]
            out.append(f"proposal: {self.rel(self.proposal_file)}"
                       + (f", {len(todo)} sections not written yet" if todo else ", every section written"))
        return out


def replace_refs(text: str, lines: list[str]) -> str:
    """Put the list under '## References': replace that section's body, or add the
    section before the draft's end sections (or at the end)."""
    src = text.splitlines()
    block = [""] + (lines or ["(no citations yet)"]) + [""]
    start = next((i for i, ln in enumerate(src) if REFS_HEADING.match(ln)), None)
    if start is not None:
        end = next((i for i in range(start + 1, len(src)) if src[i].startswith("## ")), len(src))
        new = src[:start + 1] + block + src[end:]
    else:
        at = next((i for i, ln in enumerate(src) if END.match(ln)), len(src))
        head = src[:at]
        while head and not head[-1].strip():
            head.pop()
        new = head + ["", "## References"] + block + src[at:]
    return "\n".join(new).rstrip("\n") + "\n"


CANDIDATES_HEAD = """# Topic candidates

Made with the kit's `ideate` skill (D29). Each candidate is a `## C1. Title` section
with its fields and a score (met, unclear or not met), with evidence, for each of the
pack's topic checks. Every paper named is in `sources/catalogue.csv`, and every search
named is in `sources/searches.md`. `ideas.py check` checks this file; it never edits it.

- **Domain or interest:** {interest}
- **Chosen:** not yet
"""

CANDIDATE_BLOCK = """## {id}. {title}

- **Problem:** {fill}
- **Method:** {fill}
- **Data:** {fill}
- **Baseline:** {fill}
- **Gap:** {fill}
- **Feasibility:** {fill}
- **Novelty searches:** {fill}

| Check | Score | Evidence |
|---|---|---|
{rows}
"""

SUMMARY = """# {title}

Candidate {id} in `candidates.md`, for the first supervisor meeting.

{body}
## Most cited papers, {y0}–{y1}

<!-- The {count} most cited works of {y0}–{y1} on this topic, from a logged search
(lit.py search "WORDS" --years {y0}-{y1} --sort cited -n {count}). One line each:
"1. [@key]: what it gives this topic". Each is in the catalogue (lit.py add ID --candidate). -->

## References

<!-- made by ideas.py refs {rel} --write; never typed -->
"""

PROPOSAL = """# {title}

<!--
The thesis proposal (D32), in the kit's draft format (drafts/README.md): [@key]
citations to sources/references.bib, numbers only from the notes, [AUTHORS: ...]
where only the students can decide. It is never placed in the report.
Research questions are labelled RQ1, RQ2, ... (two to four).
{note}{chosen}-->

{body}
## Changes

- {today}: skeleton made by ideas.py proposal.
"""


# --------------------------------------------------------------------------
def open_workspace(start: Path | None = None, out=print) -> Workspace:
    import workspace
    root = workspace.find_root(start)
    cfg = workspace._read_yaml(root / workspace.WORKSPACE_FILE)
    paths = {k: (root / v).resolve() for k, v in {**workspace.DEFAULT_PATHS, **(cfg.get("paths") or {})}.items()}
    pack = {}
    if cfg.get("pack"):
        try:
            pack, _ = workspace.load_pack(cfg["pack"], root)
        except Exception as e:  # noqa: BLE001  (the defaults still work)
            out(f"note: the pack {cfg['pack']} could not be read ({e}); using the kit's defaults")
    return Workspace(root, paths, pack, out=out)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, help="the workspace folder (default: this folder or one above)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new", help="add a candidate's skeleton to ideas/candidates.md")
    s.add_argument("title")
    s.add_argument("--interest", default="", help="the domain or interest, when the file is made")
    s = sub.add_parser("summary", help="make a candidate's one-page summary")
    s.add_argument("id")
    s = sub.add_parser("choose", help="record the students' choice")
    s.add_argument("id")
    s = sub.add_parser("proposal", help="make drafts/proposal.md in the pack's sections")
    s.add_argument("--title", default="")
    s = sub.add_parser("refs", help="the reference list of a Markdown file")
    s.add_argument("file", type=Path)
    s.add_argument("--write", action="store_true", help="put it under the file's '## References'")
    sub.add_parser("check", help="check the candidates, the summaries and the proposal")
    a = ap.parse_args(argv)
    try:
        ws = open_workspace(a.workspace)
    except Exception as e:  # noqa: BLE001
        print(f"!! {e}")
        return 2
    try:
        if a.cmd == "new":
            return ws.new(a.title, a.interest)
        if a.cmd == "summary":
            return ws.summary(a.id)
        if a.cmd == "choose":
            return ws.choose(a.id)
        if a.cmd == "proposal":
            return ws.proposal(a.title)
        if a.cmd == "refs":
            return ws.refs(a.file, a.write)
        if a.cmd == "check":
            return ws.check()
    except (ValueError, FileNotFoundError) as e:
        print(f"!! {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())

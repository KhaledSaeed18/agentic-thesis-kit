"""The supervisor layer: records of every exchange, rules, questions (D38-D41), and the week's facts (D42).

Run it inside a workspace (the folder with thesis.yaml), with `py` on Windows:

  new "TITLE" --channel C [--date D] [--who T] [--reviewed T] [--notes-from T]
                                 a record's skeleton, log/meetings/DATE-<slug>.md (never overwrites)
  rule add "TEXT" --applies SKILLS --check CHECK --source RECORD [--project]
  rule replace ID "TEXT" --source RECORD [--applies SKILLS] [--check CHECK]
  rule withdraw ID --source RECORD
                                 add, replace or withdraw a rule in rules/supervisor.md
                                 (--project: rules/project.md, whose source is a date and a reason)
  apply ID                       set a rule's thesis.yaml setting (run only after the students agree)
  rules [--for SKILL]            the active rules a skill follows, and whether the settings match them
  question add "TEXT"            a new open question in log/questions.md
  question asked ID RECORD       the record where it was asked
  question answer ID RECORD [--rule ID]
                                 the record of the answer, and the rule it became
  question drop ID               a question no longer needed
  open                           the open questions and the actions not done
  keep FILE RECORD               keep a file the supervisor sent back next to its record, read-only,
                                 with its SHA-256 in the record
  check                          check the records, rules, questions and progress summaries (never edits)

Every command that edits changes one table row (or copies one file) and adds a
dated line to log/CHANGELOG.md. Exit status: 0 done, 1 something to check
(listed), 2 the command could not run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

FILL = "(fill in)"
SKILLS = ("start", "doctor", "status", "ideate", "proposal", "literature", "audit", "write", "report",
          "supervisor", "progress", "experiments", "figures")
CHECKS = ("people", "audit", "xrefs", "claims", "verify", "check-notes", "ideas check", "supervisor check",
          "experiments check", "figures check")
CHANNELS = ("meeting", "email", "message", "voice", "comments", "sent")
Q_STATUS = ("open", "asked", "answered", "dropped")
RULE_COLS = ["ID", "Rule", "Applies to", "Check", "Source", "Status"]
Q_COLS = ["ID", "Question", "Status", "Asked", "Answer"]
DEFAULT_PROGRESS = ["Done", "Meetings and rules", "Open questions and actions", "Next", "Blocked"]

DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
RECORD_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-[a-z0-9][a-z0-9-]*$")
ARROW = re.compile(r"(?:→|->)\s*((?:[SJQ]\d+)(?:\s*,\s*[SJQ]\d+)*|no rule)", re.I)
REF_ID = re.compile(r"\b([SJQ]\d+)\b")
FIELD = re.compile(r"^\s*[-*]\s+\*\*(.+?):\*\*\s*(.*)$")
COMMENT = re.compile(r"<!--.*?-->", re.S)
SETTING = re.compile(r"^(report(?:\.[A-Za-z_]\w*)+)\s*=\s*(.+)$")
REPLACED = re.compile(r"^replaced by ([SJ]\d+)\s*\((\d{4}-\d{2}-\d{2})[^)]*\)$", re.I)
WITHDRAWN = re.compile(r"^withdrawn\s*\((\d{4}-\d{2}-\d{2})[^)]*\)$", re.I)
WEEK = re.compile(r"^(\d{4})-W(\d{1,2})$", re.I)
COMMIT = re.compile(r"\b[0-9a-f]{7,40}\b")
EVIDENCE = re.compile(r"`[^`]*[/.][^`]*`|\b[0-9a-f]{7,40}\b|CHANGELOG|log/|drafts/|sources/|notes/|report/|ideas/",
                      re.I)
NONE_YET = re.compile(r"^\(?none yet\)?$", re.I)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def slug(title: str, limit: int = 50) -> str:
    import records as rec
    s = re.sub(r"[^a-z0-9]+", "-", rec.ascii_fold(title or "").lower()).strip("-") or "exchange"
    if len(s) > limit:
        s = s[:limit + 1].rsplit("-", 1)[0] if "-" in s[:limit + 1] else s[:limit]
    return s


def parse_date(s: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat((s or "").strip())
    except ValueError:
        return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def content_sha256(path: Path) -> str:
    """The SHA-256 of a file's content, blind to line endings in a text file.

    A file with no NUL byte counts as text, and its CRLF line endings are read as
    LF, so the hash stays the same after Git converts line endings on checkout.
    A binary file (PNG, PDF, a Word file) is hashed as it is."""
    b = Path(path).read_bytes()
    if b"\0" not in b:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def week_range(week: str | None, today: dt.date | None = None) -> tuple[str, dt.date, dt.date]:
    """'2026-W49' -> ('2026-W49', Monday, Sunday). None: the current week."""
    if not week:
        y, w, _ = (today or dt.date.today()).isocalendar()
    else:
        m = WEEK.match(week.strip())
        if not m:
            raise ValueError(f"{week!r} is not a week like 2026-W49")
        y, w = int(m.group(1)), int(m.group(2))
    start = dt.date.fromisocalendar(y, w, 1)
    return f"{y}-W{w:02d}", start, start + dt.timedelta(days=6)


# --------------------------------------------------------------------------
# Markdown tables
# --------------------------------------------------------------------------
def split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells, cur, i = [], "", 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body) and body[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if body[i] == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += body[i]
        i += 1
    cells.append(cur.strip())
    return cells


def cell(text: str) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def row_line(cells: list[str]) -> str:
    return "| " + " | ".join(cell(c) for c in cells) + " |"


@dataclass
class Table:
    header: list
    rows: list                 # [(line index, [cells])]
    start: int                 # index of the header line
    end: int                   # index after the last row


def find_table(lines: list[str], first: str = "ID") -> Table | None:
    for i, ln in enumerate(lines):
        if ln.strip().startswith("|") and split_row(ln)[0].strip().lower() == first.lower():
            j = i + 1
            if j < len(lines) and re.match(r"^\s*\|[\s:|-]+\|?\s*$", lines[j]):
                j += 1
            rows = []
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append((j, split_row(lines[j])))
                j += 1
            return Table(split_row(ln), rows, i, j)
    return None


def table_block(cols: list[str], rows: list[list[str]]) -> list[str]:
    return [row_line(cols), "|" + "---|" * len(cols)] + [row_line(r) for r in rows]


# --------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------
@dataclass
class Rule:
    id: str
    text: str
    applies: str
    check: str
    source: str
    status: str
    line: int

    @property
    def active(self) -> bool:
        return norm(self.status) in ("active", "")

    @property
    def skills(self) -> list[str]:
        return [s.strip().lower() for s in re.split(r"[,;]", self.applies or "") if s.strip()]

    def applies_to(self, skill: str) -> bool:
        return "all" in self.skills or skill.lower() in self.skills

    @property
    def checks(self) -> list[str]:
        return [c.strip() for c in (self.check or "").split(";") if c.strip()]


RULES_HEAD = {
    "S": """# Supervisor rules

Rules the supervisor set (D39), kept by `/thesis:supervisor` (the kit's `supervisor.py`).
They narrow the template and the program rules; they never change the template.
If one would, ask the supervisor and the students before applying it.

- **Applies to:** the kit's skills that follow the rule (`write, report`), or `all`.
- **Check:** `people`; a `thesis.yaml` setting and its value (`report.keep_tables_whole = true`);
  or a kit check (`audit`, `xrefs`, `claims`, `verify`, `check-notes`, `ideas check`).
  Several are separated by `;`.
- **Source:** the record in `log/meetings/` the rule came from, by its file name.
- **Status:** `active`, `replaced by S9 (2026-12-14)` or `withdrawn (2026-12-14)`.
  A rule is never deleted, and an ID is never reused.

""",
    "J": """# Project rules

The students' own choices (D39), for example where sources are kept or a figure colour
palette. Same columns as `rules/supervisor.md`; the source is a date and a reason.
A table design for every table goes in `thesis.yaml` under `report: table_design`, with a
rule whose check is that setting.

""",
}
LEGEND = "- **Applies to:**"


def rules_file_text(prefix: str) -> str:
    return RULES_HEAD[prefix] + "\n".join(table_block(RULE_COLS, [])) + "\n"


class RulesFile:
    def __init__(self, path: Path, prefix: str):
        self.path, self.prefix = path, prefix

    def lines(self) -> list[str]:
        if not self.path.exists():
            return rules_file_text(self.prefix).splitlines()
        return self.path.read_text(encoding="utf-8").splitlines()

    def read(self) -> list[Rule]:
        lines = self.lines()
        t = find_table(lines)
        if not t:
            return []
        cols = [norm(h) for h in t.header]
        out = []
        for i, cells in t.rows:
            get = {c: (cells[k] if k < len(cells) else "") for k, c in enumerate(cols)}
            if not get.get("id") or NONE_YET.match(get.get("rule", "")):
                continue
            src = get.get("source") or get.get("source meeting date email") or get.get("since") or ""
            out.append(Rule(get["id"], get.get("rule", ""), get.get("applies to", "all" if len(cols) < 6 else ""),
                            get.get("check", "people" if len(cols) < 6 else ""), src,
                            get.get("status", "active" if len(cols) < 6 else ""), i + 1))
        return out

    def is_current(self) -> bool:
        t = find_table(self.lines())
        return bool(t) and [norm(h) for h in t.header] == [norm(c) for c in RULE_COLS]

    def write(self, rules: list[Rule]) -> None:
        lines = self.lines()
        t = find_table(lines)
        block = table_block(RULE_COLS, [[r.id, r.text, r.applies, r.check, r.source, r.status] for r in rules])
        if t:
            lines = lines[:t.start] + block + lines[t.end:]
        else:
            lines = lines + [""] + block
        if not any(ln.startswith(LEGEND) for ln in lines) and self.prefix == "S":
            # an older file: add the legend above the table
            at = find_table(lines).start
            legend = [ln for ln in RULES_HEAD["S"].splitlines() if ln.startswith(("- **", "  "))]
            lines = lines[:at] + legend + [""] + lines[at:]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")

    def next_id(self, rules: list[Rule]) -> str:
        nums = [int(m.group(1)) for r in rules for m in [re.match(rf"^{self.prefix}(\d+)$", r.id)] if m]
        return f"{self.prefix}{max(nums, default=0) + 1}"


# --------------------------------------------------------------------------
# Questions
# --------------------------------------------------------------------------
QUESTIONS_MD = """# Questions for the supervisor

Kept by `/thesis:supervisor` (D40). **Status** is `open`, `asked`, `answered` or `dropped`.
**Asked** names the record where it was asked; **Answer** names the record of the answer,
and the rule it became (`2026-12-14-review → S9`).

""" + "\n".join(table_block(Q_COLS, [])) + "\n"


@dataclass
class Question:
    id: str
    text: str
    status: str
    asked: str
    answer: str
    line: int


class QuestionsFile:
    def __init__(self, path: Path):
        self.path = path

    def lines(self) -> list[str]:
        return (self.path.read_text(encoding="utf-8") if self.path.exists() else QUESTIONS_MD).splitlines()

    def read(self) -> list[Question]:
        t = find_table(self.lines())
        out = []
        for i, c in (t.rows if t else []):
            c = c + [""] * (5 - len(c))
            if c[0] and not NONE_YET.match(c[1]):
                out.append(Question(c[0], c[1], c[2].lower(), c[3], c[4], i + 1))
        return out

    def write(self, qs: list[Question]) -> None:
        lines = self.lines()
        t = find_table(lines)
        block = table_block(Q_COLS, [[q.id, q.text, q.status, q.asked, q.answer] for q in qs])
        lines = (lines[:t.start] + block + lines[t.end:]) if t else lines + [""] + block
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------
RECORD = """# {date}: {title}

- **Date:** {date}
- **Channel:** {channel}
- **Who:** {who}
- **Reviewed:** {reviewed}
- **Notes from:** {notes}

## What was said

<!-- One point per line, in the students' words. A point that decides something ends in
→ S7 (the rule it became), → Q3 (the question it answers or raises) or → no rule.
For a `sent` record: what was sent, to whom and by which channel, and the questions asked. -->

## Actions

| What | Who | By | Done |
|---|---|---|---|
"""

MEETINGS_README = """# Exchanges with the supervisor

One record per exchange (D38), made with `/thesis:supervisor` (the kit's `supervisor.py new`):
`YYYY-MM-DD-<slug>.md`, whatever the channel.

```markdown
# 2026-12-01: First review of Chapter 1

- **Date:** 2026-12-01
- **Channel:** meeting            (meeting, email, message, voice, comments, or sent)
- **Who:** the supervisor (name); both students
- **Reviewed:** v03, sha256 1a2b3c4d...   (a snapshot, or "nothing"; for `sent`, what was sent)
- **Notes from:** typed by one student after the meeting

## What was said

- Chapter 1 stays within eight pages. → S3
- Keep the italic venue names in the references. → Q2
- The datasets look right. → no rule

## Actions

| What | Who | By | Done |
|---|---|---|---|
| Cut Chapter 1 to eight pages | both | 2026-12-08 | no |
```

- A point that decides something ends in `→ S7` (the rule it became, in `rules/supervisor.md`),
  `→ Q3` (the question it answers or raises, in `log/questions.md`) or `→ no rule`.
- A point you are not sure you understood is a question, not a rule, until the supervisor confirms it.
- **Done** is `yes`, `no`, or the date it was done.
- A file the supervisor sent back is kept next to its record, in a folder of the same name, with
  `supervisor.py keep FILE RECORD`: read-only, with its SHA-256 in the record's `## Files` table.
- The kit keeps text, not recordings: a voice message comes in as a transcript or a summary.
- The kit never sends anything: the students send every message themselves (D43).
"""

PROGRESS = """# Progress, week {week} ({start} to {end})

<!--
Made by kit.py progress --write (D42). The week's facts, each with its evidence:

{facts}

Write each section from these facts only. Every item under "{done}" ends with its
evidence: a file in backticks, a commit, or the log line's date. Never estimate hours,
and never add work that left no trace. In a pair, commits are listed by author as facts,
never as a judgement of who did more.
-->

{body}"""


@dataclass
class Record:
    path: Path
    fields: dict
    points: list              # [(line number, text, [refs])]
    actions: list             # [(line number, [cells])]
    files: list               # [(line number, file, sha)]
    sections: list

    @property
    def name(self) -> str:
        return self.path.stem

    def get(self, key: str) -> str:
        return next((v for k, v in self.fields.items() if norm(k) == norm(key)), "")

    @property
    def date(self) -> dt.date | None:
        return parse_date(self.get("Date")) or parse_date(self.name[:10])

    @property
    def title(self) -> str:
        return self.fields.get("_title", self.name)


def read_record(path: Path) -> Record:
    text = path.read_text(encoding="utf-8")
    lines = COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text).splitlines()
    fields, points, actions, files, sections = {}, [], [], [], []
    sec = ""
    for n, ln in enumerate(lines, 1):
        if ln.startswith("# ") and "_title" not in fields:
            fields["_title"] = re.sub(r"^\d{4}-\d{2}-\d{2}:\s*", "", ln[2:].strip())
        elif ln.startswith("## "):
            sec = norm(ln[3:])
            sections.append(ln[3:].strip())
        elif not sec:
            m = FIELD.match(ln)
            if m:
                fields[m.group(1).strip()] = m.group(2).strip()
        elif sec == "what was said" and re.match(r"^\s*[-*]\s+", ln):
            refs = []
            for m in ARROW.finditer(ln):
                refs += [] if m.group(1).lower() == "no rule" else REF_ID.findall(m.group(1).upper())
            points.append((n, ln.strip()[2:].strip(), refs))
        elif sec == "actions" and ln.strip().startswith("|"):
            c = split_row(ln)
            if norm(c[0]) != "what" and not re.match(r"^[\s:-]*$", "".join(c)):
                actions.append((n, c + [""] * (4 - len(c))))
        elif sec == "files" and ln.strip().startswith("|"):
            c = split_row(ln)
            if norm(c[0]) != "file" and not re.match(r"^[\s:-]*$", "".join(c)):
                files.append((n, c[0].strip("` "), (c[1] if len(c) > 1 else "").strip("` ")))
    return Record(path, fields, points, actions, files, sections)


def set_yaml(lines: list[str], parts: list[str], scalar: str) -> list[str]:
    """Set report.<a> or report.<a>.<b> in thesis.yaml's lines, keeping comments and order."""
    lines = list(lines)
    top = next((i for i, ln in enumerate(lines) if re.match(r"^report:\s*(#.*)?$", ln)), None)
    if top is None:
        lines += ["", "report:"]
        top = len(lines) - 1
    end = top + 1
    while end < len(lines) and (not lines[end].strip() or lines[end].startswith((" ", "\t"))):
        end += 1

    def find(key: str, lo: int, hi: int, indent: str) -> int | None:
        return next((i for i in range(lo, hi) if re.match(rf"^{indent}{re.escape(key)}:(\s|$)", lines[i])), None)

    def comment(line: str) -> str:
        m = re.search(r"\s+#.*$", line)
        return m.group(0) if m else ""

    a = parts[0]
    i = find(a, top + 1, end, "  ")
    if len(parts) == 1:
        if i is None:
            lines.insert(top + 1, f"  {a}: {scalar}")
        else:
            lines[i] = f"  {a}: {scalar}{comment(lines[i])}"
        return lines
    b = parts[1]
    if i is None:
        lines[top + 1:top + 1] = [f"  {a}:", f"    {b}: {scalar}"]
        return lines
    inline = lines[i].split("#")[0].split(":", 1)[1].strip()
    if inline and inline not in ("null", "~", "{}"):
        raise ValueError(f"report.{a} is written inline ({inline}); set report.{a}.{b} in thesis.yaml by hand")
    lines[i] = f"  {a}:" + ("" if inline else comment(lines[i]))   # a "null: ..." comment no longer holds
    sub_end = i + 1
    while sub_end < len(lines) and lines[sub_end].startswith("    "):
        sub_end += 1
    j = find(b, i + 1, sub_end, "    ")
    if j is None:
        lines.insert(i + 1, f"    {b}: {scalar}")
    else:
        lines[j] = f"    {b}: {scalar}{comment(lines[j])}"
    return lines


def action_done(cells: list[str]) -> bool:
    v = norm(cells[3])
    return v in ("yes", "done") or bool(DATE.search(cells[3]))


# --------------------------------------------------------------------------
# The workspace
# --------------------------------------------------------------------------
class Workspace:
    def __init__(self, root: Path, paths: dict, config: dict, pack: dict, out=print, today: dt.date | None = None):
        self.root, self.paths, self.config, self.pack, self.out = root, paths, config, pack, out
        self.today = today or dt.date.today()
        self.meetings = paths.get("meetings") or (paths["log"] / "meetings")
        self.supervisor = RulesFile(paths["rules"] / "supervisor.md", "S")
        self.project = RulesFile(paths["rules"] / "project.md", "J")
        self.questions = QuestionsFile(paths.get("questions") or (paths["log"] / "questions.md"))
        self.progress_dir = paths.get("progress") or (paths["log"] / "progress")

    def rel(self, p: Path) -> str:
        try:
            return Path(p).resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return str(p)

    # ---------------------------------------------- shared
    def log(self, line: str) -> None:
        p = self.paths["log"] / "CHANGELOG.md"
        text = p.read_text(encoding="utf-8") if p.exists() else "# Changelog\n"
        heads = re.findall(r"(?m)^## (\d{4}-\d{2}-\d{2})\s*$", text)
        text = text.rstrip("\n") + "\n"
        if not heads or heads[-1] != self.today.isoformat():
            text += f"\n## {self.today.isoformat()}\n\n"
        text += f"- {line}\n"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")

    def records(self) -> list[Record]:
        if not self.meetings.exists():
            return []
        return [read_record(p) for p in sorted(self.meetings.glob("*.md")) if p.name.lower() != "readme.md"]

    def record_path(self, name: str) -> Path | None:
        """A record named by its file name, with or without .md, a path, or a Markdown link."""
        s = (name or "").strip().strip("`")
        m = re.search(r"\]\(([^)]+)\)", s)
        if m:
            s = m.group(1)
        s = s.split("→")[0].split("->")[0].strip().strip("`")
        if not s:
            return None
        stem = Path(s.replace("\\", "/")).name
        stem = stem[:-3] if stem.lower().endswith(".md") else stem
        p = self.meetings / f"{stem}.md"
        return p if p.exists() else None

    def rules_file(self, rid: str) -> RulesFile:
        return self.project if rid.upper().startswith("J") else self.supervisor

    def all_rules(self) -> list[Rule]:
        return self.supervisor.read() + self.project.read()

    def setting(self, dotted: str):
        import workspace
        cfg = {"report": {**workspace.DEFAULT_REPORT, **(self.config.get("report") or {})}}
        cur = cfg
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return KeyError
            cur = cur[part]
        return cur

    def setting_problem(self, rule: Rule, chk: str) -> str | None:
        m = SETTING.match(chk)
        if not m:
            return None
        import workspace
        key, want_s = m.group(1), m.group(2).strip()
        top = key.split(".")[1]
        if top not in workspace.DEFAULT_REPORT:
            return f"{rule.id}: `{key}` is not a report setting the kit knows ({', '.join(workspace.DEFAULT_REPORT)})"
        have = self.setting(key)
        try:
            import yaml
            want = yaml.safe_load(want_s)
        except Exception:  # noqa: BLE001
            want = want_s
        if have is KeyError:
            have = None
        same = (have == want) or (str(have).strip().lower() == str(want).strip().lower())
        if isinstance(have, (int, float)) and isinstance(want, (int, float)):
            same = abs(float(have) - float(want)) < 1e-9
        if not same:
            now = "does not set it" if have is None else f"has {have!r}"
            return (f"{rule.id} wants `{key} = {want_s}`, but thesis.yaml {now}: after the students agree, "
                    f"`supervisor.py apply {rule.id}` sets it (or change the rule)")
        return None

    def apply(self, rid: str) -> int:
        """Write an active rule's settings into thesis.yaml, keeping the file's comments.
        Run only after the students agree (D39)."""
        import yaml
        rule = next((r for r in self.all_rules() if r.id.upper() == rid.upper()), None)
        if not rule:
            raise ValueError(f"no rule {rid}")
        if not rule.active:
            raise ValueError(f"{rule.id} is not active ({rule.status})")
        todo = [SETTING.match(c) for c in rule.checks if SETTING.match(c)]
        if not todo:
            raise ValueError(f"{rule.id}'s check names no thesis.yaml setting")
        y = self.root / "thesis.yaml"
        lines = y.read_text(encoding="utf-8").splitlines()
        changed = []
        for m in todo:
            if not self.setting_problem(rule, m.group(0)):
                continue
            parts = m.group(1).split(".")[1:]
            if len(parts) > 2:
                raise ValueError(f"{m.group(1)}: the kit sets settings at most two levels below report:")
            value = yaml.safe_load(m.group(2).strip())
            scalar = yaml.safe_dump(value, default_flow_style=True, allow_unicode=True).strip()
            scalar = scalar[:-3].strip() if scalar.endswith("...") else scalar
            lines = set_yaml(lines, parts, scalar)
            changed.append(f"{m.group(1)} = {scalar}")
        if not changed:
            self.out(f"thesis.yaml already matches {rule.id}; nothing changed")
            return 0
        y.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        self.config = yaml.safe_load(y.read_text(encoding="utf-8")) or {}
        left = self.settings_notes([rule])
        if left:
            raise ValueError("thesis.yaml was changed but still does not match: " + "; ".join(left))
        self.log(f"thesis.yaml set for rule {rule.id}: " + "; ".join(changed) + ".")
        self.out(f"thesis.yaml: {'; '.join(changed)} (rule {rule.id})")
        return 0

    # ---------------------------------------------- new record
    def new(self, title: str, channel: str, date: str = "", who: str = "", reviewed: str = "",
            notes_from: str = "") -> int:
        title = " ".join((title or "").split())
        if not title:
            raise ValueError("give the exchange a short title")
        if channel not in CHANNELS:
            raise ValueError(f"the channel is one of: {', '.join(CHANNELS)}")
        d = parse_date(date) if date else self.today
        if not d:
            raise ValueError(f"{date!r} is not a date like 2026-12-01")
        p = self.meetings / f"{d.isoformat()}-{slug(title)}.md"
        if p.exists():
            self.out(f"{self.rel(p)} exists; nothing changed")
            return 1
        self.meetings.mkdir(parents=True, exist_ok=True)
        p.write_text(RECORD.format(date=d.isoformat(), title=title, channel=channel, who=who or FILL,
                                   reviewed=reviewed or ("nothing" if channel != "sent" else FILL),
                                   notes=notes_from or FILL), encoding="utf-8", newline="\n")
        self.log(f"Record of the exchange of {d.isoformat()} ({channel}): `{self.rel(p)}`.")
        self.out(f"made {self.rel(p)}")
        return 0

    # ---------------------------------------------- rules
    def check_rule_args(self, applies: str, check: str) -> None:
        skills = [s.strip().lower() for s in re.split(r"[,;]", applies or "") if s.strip()]
        bad = [s for s in skills if s not in SKILLS and s != "all"]
        if not skills or bad:
            raise ValueError(f"--applies takes the kit's skills ({', '.join(SKILLS)}) or `all`"
                             + (f"; not {', '.join(bad)}" if bad else ""))
        for c in [c.strip() for c in (check or "").split(";") if c.strip()] or [""]:
            m = SETTING.match(c)
            if c not in CHECKS and not m:
                raise ValueError(f"--check is `people`, a kit check ({', '.join(CHECKS[1:])}) or a setting "
                                 f"like `report.keep_tables_whole = true`; not {c!r}")
            if m:
                import workspace
                top = m.group(1).split(".")[1]
                if top not in workspace.DEFAULT_REPORT:
                    raise ValueError(f"`{m.group(1)}` is not a report setting the kit knows "
                                     f"({', '.join(workspace.DEFAULT_REPORT)})")

    def source_for(self, source: str, project: bool) -> str:
        if project:
            if not source.strip():
                raise ValueError("a project rule's --source is a date and a reason")
            return source.strip()
        p = self.record_path(source)
        if not p:
            raise ValueError(f"no record {source!r} in {self.rel(self.meetings)}/: make it first "
                             "(supervisor.py new)")
        return p.stem

    def rule_add(self, text: str, applies: str, check: str, source: str, project: bool = False) -> int:
        text = " ".join((text or "").split())
        if not text:
            raise ValueError("give the rule's text")
        self.check_rule_args(applies, check)
        src = self.source_for(source, project)
        f = self.project if project else self.supervisor
        rules = f.read()
        rid = f.next_id(rules)
        rules.append(Rule(rid, text, ", ".join(s.strip() for s in applies.split(",")), check.strip(), src,
                          "active", 0))
        f.write(rules)
        self.log(f"Rule {rid} added (`{self.rel(f.path)}`), from {src}: {text}")
        self.out(f"added {rid} to {self.rel(f.path)}")
        for line in self.settings_notes([rules[-1]]):
            self.out(f"  note: {line}")
        return 0

    def rule_replace(self, rid: str, text: str, source: str, applies: str = "", check: str = "") -> int:
        f = self.rules_file(rid)
        project = f is self.project
        rules = f.read()
        old = next((r for r in rules if r.id.upper() == rid.upper()), None)
        if not old:
            raise ValueError(f"no rule {rid} in {self.rel(f.path)}")
        if not old.active:
            raise ValueError(f"{rid} is not active ({old.status})")
        applies, check = applies or old.applies, check or old.check
        self.check_rule_args(applies, check)
        src = self.source_for(source, project)
        new_id = f.next_id(rules)
        when = self.source_date(src).isoformat()
        old.status = f"replaced by {new_id} ({when})"
        rules.append(Rule(new_id, " ".join(text.split()), applies, check, src, "active", 0))
        f.write(rules)
        self.log(f"Rule {old.id} replaced by {new_id} (`{self.rel(f.path)}`), from {src}: {text}")
        self.out(f"{old.id} replaced by {new_id} in {self.rel(f.path)}")
        for line in self.settings_notes([rules[-1]]):
            self.out(f"  note: {line}")
        return 0

    def rule_withdraw(self, rid: str, source: str) -> int:
        f = self.rules_file(rid)
        rules = f.read()
        old = next((r for r in rules if r.id.upper() == rid.upper()), None)
        if not old:
            raise ValueError(f"no rule {rid} in {self.rel(f.path)}")
        if not old.active:
            raise ValueError(f"{rid} is not active ({old.status})")
        src = self.source_for(source, f is self.project)
        old.status = f"withdrawn ({self.source_date(src).isoformat()}, {src})"
        f.write(rules)
        self.log(f"Rule {old.id} withdrawn (`{self.rel(f.path)}`), from {src}.")
        self.out(f"withdrew {old.id} in {self.rel(f.path)}")
        return 0

    def source_date(self, src: str) -> dt.date:
        m = DATE.search(src or "")
        return parse_date(m.group(1)) if m else self.today

    def settings_notes(self, rules: list[Rule]) -> list[str]:
        out = []
        for r in rules:
            if r.active:
                for c in r.checks:
                    p = self.setting_problem(r, c)
                    if p:
                        out.append(p)
        return out

    def rules_for(self, skill: str = "") -> int:
        skill = (skill or "").strip().lower()
        if skill and skill not in SKILLS:
            raise ValueError(f"the skills are: {', '.join(SKILLS)}")
        active = [r for r in self.all_rules() if r.active and (not skill or r.applies_to(skill))]
        who = f"for {skill}" if skill else "in all"
        if not active:
            self.out(f"no active rules {who} (rules/supervisor.md, rules/project.md)")
        else:
            self.out(f"active rules {who} ({len(active)}):")
            for r in active:
                self.out(f"  {r.id:4} {r.text}  [check: {r.check or '?'}; from {r.source}]")
        notes = self.settings_notes(active)
        for n in notes:
            self.out(f"  !! {n}")
        if not notes and any(SETTING.match(c) for r in active for c in r.checks):
            self.out("settings: thesis.yaml matches every rule's setting")
        return 1 if notes else 0

    # ---------------------------------------------- questions
    def question(self, action: str, qid: str = "", text: str = "", record: str = "", rule: str = "") -> int:
        qs = self.questions.read()
        if action == "add":
            text = " ".join((text or "").split())
            if not text:
                raise ValueError("give the question's text")
            nums = [int(q.id[1:]) for q in qs if re.match(r"^Q\d+$", q.id)]
            q = Question(f"Q{max(nums, default=0) + 1}", text, "open", "", "", 0)
            qs.append(q)
            self.questions.write(qs)
            self.log(f"Question {q.id} added (`{self.rel(self.questions.path)}`): {text}")
            self.out(f"added {q.id} to {self.rel(self.questions.path)}")
            return 0
        q = next((q for q in qs if q.id.upper() == (qid or "").upper()), None)
        if not q:
            raise ValueError(f"no question {qid} in {self.rel(self.questions.path)}")
        if action == "asked":
            p = self.record_path(record)
            if not p:
                raise ValueError(f"no record {record!r} in {self.rel(self.meetings)}/")
            q.status, q.asked = ("asked" if q.status in ("open", "asked") else q.status), p.stem
            msg = f"Question {q.id} asked in {p.stem}."
        elif action == "answer":
            p = self.record_path(record)
            if not p:
                raise ValueError(f"no record {record!r} in {self.rel(self.meetings)}/")
            if rule:
                if not any(r.id.upper() == rule.upper() for r in self.all_rules()):
                    raise ValueError(f"no rule {rule}: add it first (supervisor.py rule add)")
            q.status, q.answer = "answered", p.stem + (f" → {rule.upper()}" if rule else "")
            msg = f"Question {q.id} answered in {p.stem}" + (f", rule {rule.upper()}." if rule else ".")
        elif action == "drop":
            q.status = "dropped"
            msg = f"Question {q.id} dropped."
        else:
            raise ValueError(f"unknown question action {action!r}")
        self.questions.write(qs)
        self.log(msg)
        self.out(msg)
        return 0

    def open_items(self) -> tuple[list[Question], list[tuple[Record, list[str]]]]:
        qs = [q for q in self.questions.read() if q.status in ("open", "asked")]
        acts = [(r, c) for r in self.records() for _, c in r.actions if not action_done(c)]
        return qs, acts

    def show_open(self) -> int:
        qs, acts = self.open_items()
        self.out(f"open questions: {len(qs)}")
        for q in qs:
            self.out(f"  {q.id:4} {q.text}" + (f"  (asked in {q.asked})" if q.asked else ""))
        self.out(f"actions not done: {len(acts)}")
        for r, c in acts:
            self.out(f"  {c[0]}  (who: {c[1] or '?'}; by: {c[2] or '?'}; from {r.name})")
        return 0

    # ---------------------------------------------- keep
    def keep(self, file: Path, record: str) -> int:
        import workspace
        src = workspace.file_arg(file, self.root)
        if not src.is_file():
            raise FileNotFoundError(f"no file {file}")
        p = self.record_path(record)
        if not p:
            raise ValueError(f"no record {record!r} in {self.rel(self.meetings)}/")
        folder = p.with_suffix("")
        dest = folder / src.name
        if dest.exists():
            self.out(f"{self.rel(dest)} exists; nothing changed")
            return 1
        folder.mkdir(exist_ok=True)
        shutil.copy2(src, dest)
        os.chmod(dest, stat.S_IREAD)
        digest = sha256(dest)
        lines = p.read_text(encoding="utf-8").splitlines()
        at = next((i for i, ln in enumerate(lines) if norm(ln[3:]) == "files" and ln.startswith("## ")), None)
        row = row_line([f"`{src.name}`", f"`{digest}`"])
        if at is None:
            while lines and not lines[-1].strip():
                lines.pop()
            lines += ["", "## Files", "", "Kept unchanged and read-only in the folder of the same name "
                      "(`supervisor.py keep`).", "", "| File | SHA-256 |", "|---|---|", row]
        else:
            t = find_table(lines[at:], "File")
            if t:
                lines.insert(at + t.end, row)
            else:
                lines[at + 1:at + 1] = ["", "| File | SHA-256 |", "|---|---|", row]
        p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        self.log(f"Kept `{self.rel(dest)}` (sha256 {digest[:12]}...), sent back with {p.stem}.")
        self.out(f"kept {self.rel(dest)} (read-only), sha256 {digest}")
        return 0

    # ---------------------------------------------- check
    def check(self) -> int:
        problems: list[str] = []
        notes: list[str] = []
        recs = self.records()
        names = {r.name for r in recs}
        rules = self.all_rules()
        ids = [r.id.upper() for r in rules]
        qs = self.questions.read()
        qids = [q.id.upper() for q in qs]

        # records
        if self.meetings.exists():
            for p in sorted(self.meetings.iterdir()):
                if p.is_dir() and not (self.meetings / f"{p.name}.md").exists():
                    problems.append(f"{self.rel(p)}/: a folder with no record of the same name")
        for r in recs:
            where = self.rel(r.path)
            if not RECORD_NAME.match(r.name):
                problems.append(f"{where}: the file name is not DATE-slug (2026-12-01-first-meeting.md)")
            d = parse_date(r.get("Date"))
            if not d:
                problems.append(f"{where}: no **Date:** like 2026-12-01")
            elif r.name[:10] != d.isoformat():
                problems.append(f"{where}: the date {d} differs from the file name's")
            ch = norm(r.get("Channel"))
            if ch not in CHANNELS:
                problems.append(f"{where}: **Channel:** is one of {', '.join(CHANNELS)}")
            for k in ("Who", "Notes from"):
                if not r.get(k) or FILL in r.get(k):
                    problems.append(f"{where}: **{k}:** is not filled in")
            if "What was said" not in r.sections:
                problems.append(f"{where}: no `## What was said` section")
            elif not r.points:
                problems.append(f"{where}: `## What was said` has no points")
            for n, text, refs in r.points:
                for ref in refs:
                    if ref.startswith(("S", "J")) and ref not in ids:
                        problems.append(f"{where}:{n}: → {ref}, but there is no rule {ref}")
                    if ref.startswith("Q") and ref not in qids:
                        problems.append(f"{where}:{n}: → {ref}, but there is no question {ref}")
            for n, c in r.actions:
                if not c[0].strip():
                    problems.append(f"{where}:{n}: an action with no text")
                if c[2].strip() and not parse_date(c[2]) and norm(c[2]) not in ("next meeting", "ongoing"):
                    notes.append(f"{where}:{n}: **By** {c[2]!r} is not a date")
            # kept files
            folder = r.path.with_suffix("")
            listed = {f: (n, sha) for n, f, sha in r.files}
            for f, (n, sha) in listed.items():
                fp = folder / f
                if not fp.exists():
                    problems.append(f"{where}:{n}: kept file {f} is missing from {self.rel(folder)}/")
                elif sha and sha256(fp) != sha:
                    problems.append(f"{where}:{n}: kept file {f} CHANGED (SHA-256 differs): restore it")
            if folder.is_dir():
                for fp in sorted(folder.iterdir()):
                    if fp.is_file() and fp.name not in listed:
                        problems.append(f"{self.rel(fp)}: not listed in the record's `## Files` "
                                        "(keep files with supervisor.py keep)")

        # rules
        for f in (self.supervisor, self.project):
            if f.path.exists() and not f.is_current():
                problems.append(f"{self.rel(f.path)}: the table lacks the columns Applies to, Check and Status "
                                "(kit.py update adds them, keeping every row)")
        seen = set()
        for r in rules:
            where = f"{self.rel(self.rules_file(r.id).path)}:{r.line} {r.id}"
            if r.id.upper() in seen:
                problems.append(f"{where}: the ID is used twice")
            seen.add(r.id.upper())
            if not r.text.strip():
                problems.append(f"{where}: no rule text")
            bad = [s for s in r.skills if s not in SKILLS and s != "all"]
            if not r.skills or bad:
                problems.append(f"{where}: **Applies to** names the kit's skills or `all`"
                                + (f" (not {', '.join(bad)})" if bad else ""))
            for c in r.checks or [""]:
                if c not in CHECKS and not SETTING.match(c):
                    problems.append(f"{where}: **Check** {c!r} is not `people`, a kit check or a setting")
            st = r.status.strip()
            mr, mw = REPLACED.match(st), WITHDRAWN.match(st)
            if not (r.active or mr or mw):
                problems.append(f"{where}: **Status** is `active`, `replaced by S9 (date)` or `withdrawn (date)`")
            if mr and mr.group(1).upper() not in ids:
                problems.append(f"{where}: replaced by {mr.group(1)}, which does not exist")
            if mr and mr.group(1).upper() == r.id.upper():
                problems.append(f"{where}: replaced by itself")
            if r.id.upper().startswith("S"):
                rp = self.record_path(r.source)
                if rp:
                    rec = next(x for x in recs if x.path == rp)
                    if not any(r.id.upper() in refs for _, _, refs in rec.points):
                        problems.append(f"{where}: comes from {rp.stem}, but no point there ends in → {r.id}")
                elif RECORD_NAME.match(Path(r.source.strip("` ")).stem or ""):
                    problems.append(f"{where}: its source {r.source} is not in {self.rel(self.meetings)}/")
                else:
                    notes.append(f"{where}: its source ({r.source or 'none'}) is not a record in "
                                 f"{self.rel(self.meetings)}/; write the record if there is one")
            if r.active:
                for c in r.checks:
                    p = self.setting_problem(r, c)
                    if p:
                        problems.append(p)
        # every rule a record names comes from it, or replaced one that did
        # (checked from the record's side above)

        # questions
        if self.questions.path.exists():
            seenq = set()
            for q in qs:
                where = f"{self.rel(self.questions.path)}:{q.line} {q.id}"
                if not re.match(r"^Q\d+$", q.id):
                    problems.append(f"{where}: IDs are Q1, Q2, ...")
                if q.id.upper() in seenq:
                    problems.append(f"{where}: the ID is used twice")
                seenq.add(q.id.upper())
                if q.status not in Q_STATUS:
                    problems.append(f"{where}: **Status** is one of {', '.join(Q_STATUS)}")
                if q.status in ("asked", "answered") and q.asked and not self.record_path(q.asked):
                    problems.append(f"{where}: asked in {q.asked}, which is not a record")
                if q.status == "asked" and not q.asked:
                    problems.append(f"{where}: asked, but **Asked** names no record")
                if q.status == "answered":
                    if not self.record_path(q.answer):
                        problems.append(f"{where}: answered, but **Answer** names no record")
                    for rid in REF_ID.findall(q.answer.split("→")[-1] if "→" in q.answer else ""):
                        if rid.upper() not in ids:
                            problems.append(f"{where}: its answer became {rid}, which does not exist")

        # progress summaries
        for p in self.progress_files():
            problems += self.check_progress(p)

        for p in problems:
            self.out(f"  !! {p}")
        for n in notes:
            self.out(f"  note: {n}")
        n_active = sum(1 for r in rules if r.active)
        qopen = sum(1 for q in qs if q.status in ("open", "asked"))
        self.out(f"records: {len(recs)}; rules: {len(rules)} ({n_active} active); questions: {len(qs)} "
                 f"({qopen} open); progress summaries: {len(self.progress_files())}")
        self.out("RESULT: " + ("PASS" if not problems else f"{len(problems)} to check"))
        return 1 if problems else 0

    # ---------------------------------------------- progress
    def progress_sections(self) -> list[str]:
        return list((self.pack.get("progress") or {}).get("sections") or DEFAULT_PROGRESS)

    def progress_files(self) -> list[Path]:
        if not self.progress_dir.exists():
            return []
        return sorted(p for p in self.progress_dir.glob("*.md") if p.name.lower() != "readme.md")

    def check_progress(self, p: Path) -> list[str]:
        out = []
        where = self.rel(p)
        if not WEEK.match(p.stem):
            out.append(f"{where}: the file name is the week, like 2026-W49.md")
        text = COMMENT.sub("", p.read_text(encoding="utf-8"))
        heads = [norm(h) for h in re.findall(r"(?m)^##\s+(.+?)\s*$", text)]
        sections = self.progress_sections()
        for s in sections:
            if norm(s) not in heads:
                out.append(f"{where}: no `## {s}` section")
        if FILL in text:
            out.append(f"{where}: a section is not written yet ({FILL})")
        done = norm(sections[0]) if sections else "done"
        body = re.split(r"(?m)^##\s+", text)
        for chunk in body[1:]:
            head, _, rest = chunk.partition("\n")
            if norm(head) != done:
                continue
            for ln in rest.splitlines():
                if re.match(r"^\s*[-*]\s+", ln) and not EVIDENCE.search(ln):
                    out.append(f"{where}: an item under `{head.strip()}` gives no evidence: {ln.strip()[:70]}")
        return out

    def week_facts(self, week: str | None = None) -> tuple[str, dt.date, dt.date, dict]:
        wk, start, end = week_range(week, self.today)
        within = (lambda d: d is not None and start <= d <= end)
        facts = {"done": [], "meetings": [], "open": []}
        q_added: dict[str, dt.date] = {}
        # the workspace log. Lines this engine wrote about records and rules are left out:
        # the records and rules themselves are listed below.
        logp = self.paths["log"] / "CHANGELOG.md"
        if logp.exists():
            day = None
            for ln in logp.read_text(encoding="utf-8").splitlines():
                m = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$", ln)
                if m:
                    day = parse_date(m.group(1))
                    continue
                if not re.match(r"^\s*[-*]\s+", ln):
                    continue
                text = ln.strip()[2:].strip()
                mq = re.match(r"^Question (Q\d+) added\b", text)
                if mq and day:
                    q_added.setdefault(mq.group(1).upper(), day)
                if not within(day) or re.match(r"^(Record of the exchange|Rule [SJ]\d+ )", text):
                    continue
                kind = "meetings" if re.match(r"^(Question Q\d+|Kept |thesis\.yaml set for rule)", text) else "done"
                facts[kind].append(f"{text} (log/CHANGELOG.md, {day})")
        # git
        if (self.root / ".git").exists():
            try:
                res = subprocess.run(["git", "-C", str(self.root), "log", f"--since={start} 00:00",
                                      f"--until={end} 23:59:59", "--date=short", "--format=%h\t%an\t%ad\t%s"],
                                     capture_output=True, text=True, encoding="utf-8", timeout=30)
                for ln in res.stdout.splitlines():
                    h, an, ad, s = (ln.split("\t") + ["", "", "", ""])[:4]
                    facts["done"].append(f"commit {h} by {an}, {ad}: {s}")
            except (OSError, subprocess.SubprocessError):
                pass
        # drafts' change lists
        drafts = self.paths.get("drafts")
        if drafts and drafts.exists():
            for p in sorted(drafts.glob("*.md")):
                if p.name.lower() == "readme.md":
                    continue
                text = p.read_text(encoding="utf-8")
                m = re.search(r"(?ms)^## Changes\s*$(.*?)(?=^## |\Z)", text)
                for ln in (m.group(1).splitlines() if m else []):
                    mm = re.match(r"^\s*[-*]\s+(\d{4}-\d{2}-\d{2}):?\s*(.*)$", ln)
                    if mm and within(parse_date(mm.group(1))):
                        facts["done"].append(f"{mm.group(2)} (`{self.rel(p)}`, {mm.group(1)})")
        # searches
        sp = self.paths.get("searches")
        if sp and sp.exists():
            t = find_table(sp.read_text(encoding="utf-8").splitlines(), "Date")
            rows = [c for _, c in (t.rows if t else []) if within(parse_date(c[0]))]
            if rows:
                words = "; ".join(c[1] for c in rows[:5]) + ("; ..." if len(rows) > 5 else "")
                facts["done"].append(f"{len(rows)} literature searches logged: {words} (`{self.rel(sp)}`)")
        # snapshots
        vp = self.paths.get("versions_log")
        if vp and vp.exists():
            for ln in vp.read_text(encoding="utf-8").splitlines():
                if ln.startswith("| v"):
                    c = split_row(ln)
                    if len(c) > 1 and within(parse_date(c[1])):
                        facts["done"].append(f"snapshot {c[0]}" + (f": {c[4]}" if len(c) > 4 and c[4] else "")
                                             + f" (`{self.rel(vp)}`, {c[1]})")
        # records and rules
        recs = self.records()
        for r in recs:
            if within(r.date):
                facts["meetings"].append(f"{r.get('Channel') or 'exchange'} on {r.date}: {r.title} "
                                         f"(`{self.rel(r.path)}`)")
        for r in self.all_rules():
            d = self.source_date(r.source) if self.record_path(r.source) else None
            if within(d):
                facts["meetings"].append(f"rule {r.id} from {r.source}: {r.text}")
            m = REPLACED.match(r.status.strip()) or WITHDRAWN.match(r.status.strip())
            if m and within(parse_date(m.groups()[-1])):
                facts["meetings"].append(f"rule {r.id} {r.status}")
        # questions and actions, as they stood at the end of the week
        for q in self.questions.read():
            answered = self.source_date(q.answer) if q.status == "answered" and self.record_path(q.answer) else None
            if within(answered):
                facts["meetings"].append(f"question {q.id} answered in {q.answer}: {q.text}")
            added = q_added.get(q.id.upper())
            existed = added is None or added <= end
            still_open = q.status in ("open", "asked") or (answered is not None and answered > end)
            if existed and still_open:
                asked = self.source_date(q.asked) if q.asked and self.record_path(q.asked) else None
                state = "asked" if asked and asked <= end else "open"
                facts["open"].append(f"question {q.id} ({state}): {q.text}")
        for r in recs:
            if r.date and r.date > end:
                continue
            for _, c in r.actions:
                m = DATE.search(c[3])
                done_on = parse_date(m.group(1)) if m else None
                if within(done_on):
                    facts["done"].append(f"action from {r.name} done: {c[0]} (`{self.rel(r.path)}`)")
                elif not action_done(c) or (done_on and done_on > end):
                    due = parse_date(c[2])
                    late = " LATE" if due and due < end else ""
                    facts["open"].append(f"action from {r.name}: {c[0]} (who: {c[1] or '?'}; by: {c[2] or '?'})"
                                         + late)
        # experiments planned with no counted run (runs, datasets and figures are in the log above)
        import experiments
        ex = experiments.Experiments(self)
        runs = ex.runs()
        for e in ex.plan():
            if not [r for r in runs if r.experiment == e.eid and r.counted]:
                facts["open"].append(f"experiment {e.eid} planned, no counted run yet: {e.title} "
                                     f"(`{self.rel(ex.plan_path)}`)")
        return wk, start, end, facts

    def progress(self, week: str | None = None, write: bool = False) -> int:
        wk, start, end, facts = self.week_facts(week)
        titles = {"done": "Done", "meetings": "Meetings and rules", "open": "Open questions and actions"}
        self.out(f"week {wk} ({start} to {end})")
        for k, title in titles.items():
            self.out(f"{title}: {len(facts[k])}")
            for f in facts[k]:
                self.out(f"  - {f}")
        if not any(facts.values()):
            self.out("  nothing was logged this week")
        if not write:
            return 0
        p = self.progress_dir / f"{wk}.md"
        if p.exists():
            self.out(f"{self.rel(p)} exists; nothing changed")
            return 1
        sections = self.progress_sections()
        flat = []
        for k, title in titles.items():
            flat.append(f"{title}:")
            flat += [f"  - {f}" for f in facts[k]] or ["  (none)"]
        body = "".join(f"## {s}\n\n{FILL}\n\n" for s in sections)
        self.progress_dir.mkdir(parents=True, exist_ok=True)
        text = PROGRESS.format(week=wk, start=start, end=end, facts="\n".join(flat).replace("-->", "->"),
                               done=sections[0] if sections else "Done", body=body)
        p.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        self.out(f"made {self.rel(p)}")
        return 0


# --------------------------------------------------------------------------
def open_workspace(start: Path | None = None, out=print, today: dt.date | None = None) -> Workspace:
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
    return Workspace(root, paths, cfg, pack, out=out, today=today)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, help="the workspace folder (default: this folder or one above)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new", help="a record's skeleton in log/meetings/")
    s.add_argument("title")
    s.add_argument("--channel", required=True, choices=CHANNELS)
    s.add_argument("--date", default="")
    s.add_argument("--who", default="")
    s.add_argument("--reviewed", default="", help="the snapshot reviewed (or, for `sent`, what was sent)")
    s.add_argument("--notes-from", default="", help="typed notes, a photo, a transcript, a summary; and by whom")
    s = sub.add_parser("rule", help="add, replace or withdraw a rule")
    rs = s.add_subparsers(dest="action", required=True)
    r = rs.add_parser("add")
    r.add_argument("text")
    r.add_argument("--applies", required=True, help="skills separated by commas, or all")
    r.add_argument("--check", required=True, help="people, a kit check, or a setting like report.x = y")
    r.add_argument("--source", required=True, help="the record (a project rule: a date and a reason)")
    r.add_argument("--project", action="store_true", help="a rule of the students' own (rules/project.md)")
    r = rs.add_parser("replace")
    r.add_argument("id")
    r.add_argument("text")
    r.add_argument("--source", required=True)
    r.add_argument("--applies", default="")
    r.add_argument("--check", default="")
    r = rs.add_parser("withdraw")
    r.add_argument("id")
    r.add_argument("--source", required=True)
    s = sub.add_parser("apply", help="set a rule's setting in thesis.yaml (after the students agree)")
    s.add_argument("id")
    s = sub.add_parser("rules", help="the active rules a skill follows")
    s.add_argument("--for", dest="skill", default="")
    s = sub.add_parser("question", help="add a question, or mark it asked, answered or dropped")
    qs = s.add_subparsers(dest="action", required=True)
    q = qs.add_parser("add")
    q.add_argument("text")
    q = qs.add_parser("asked")
    q.add_argument("id")
    q.add_argument("record")
    q = qs.add_parser("answer")
    q.add_argument("id")
    q.add_argument("record")
    q.add_argument("--rule", default="")
    q = qs.add_parser("drop")
    q.add_argument("id")
    sub.add_parser("open", help="the open questions and the actions not done")
    s = sub.add_parser("keep", help="keep a file the supervisor sent back next to its record")
    s.add_argument("file", type=Path)
    s.add_argument("record")
    sub.add_parser("check", help="check the records, rules, questions and progress summaries")
    a = ap.parse_args(argv)
    try:
        ws = open_workspace(a.workspace)
    except Exception as e:  # noqa: BLE001
        print(f"!! {e}")
        return 2
    try:
        if a.cmd == "new":
            return ws.new(a.title, a.channel, a.date, a.who, a.reviewed, a.notes_from)
        if a.cmd == "rule":
            if a.action == "add":
                return ws.rule_add(a.text, a.applies, a.check, a.source, a.project)
            if a.action == "replace":
                return ws.rule_replace(a.id, a.text, a.source, a.applies, a.check)
            return ws.rule_withdraw(a.id, a.source)
        if a.cmd == "apply":
            return ws.apply(a.id)
        if a.cmd == "rules":
            return ws.rules_for(a.skill)
        if a.cmd == "question":
            return ws.question(a.action, getattr(a, "id", ""), getattr(a, "text", ""), getattr(a, "record", ""),
                               getattr(a, "rule", ""))
        if a.cmd == "open":
            return ws.show_open()
        if a.cmd == "keep":
            return ws.keep(a.file, a.record)
        if a.cmd == "check":
            return ws.check()
    except (ValueError, FileNotFoundError) as e:
        print(f"!! {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())

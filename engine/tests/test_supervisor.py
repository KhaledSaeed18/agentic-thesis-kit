"""The supervisor layer (supervisor.py), kit.py progress and update, and the guard hook, in scratch workspaces.

    py -m unittest discover -s engine/tests
"""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit  # noqa: E402
import supervisor as sup  # noqa: E402

KIT = Path(__file__).resolve().parents[2]
DAY = dt.date(2026, 12, 3)                 # a Thursday in 2026-W49
THESIS_YAML = """kit_version: 0.3.0
pack: liu-mcce
template: cce-2025-2026
part: A
stage: write
report:
  keep_tables_whole: true        # a table's caption and rows stay on one page
  figure_width: 0.95             # share of the text width
  table_design: null             # null: the template's sample table look
"""
OLD_SUPERVISOR = """# Supervisor rules

Rules the supervisor set, one per line, each with an ID and where it came from.

| ID | Rule | Source (meeting date, email) |
|---|---|---|
| S1 | Chapter 1 stays within eight pages. | Meeting, 2026-11-08 |
| S2 | No table is split across pages. | Email, 2026-11-30 |
"""
OLD_PROJECT = """# Project rules

| ID | Rule | Since |
|---|---|---|
| J1 | (none yet) | |
"""


class Out(io.StringIO):
    def reconfigure(self, **kw):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "ws"
        self.root.mkdir()
        (self.root / "thesis.yaml").write_text(THESIS_YAML, encoding="utf-8")
        for rel, content in kit.supervisor_files():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        self.lines = []
        self.ws = self.open()

    def tearDown(self):
        for p in self.root.rglob("*"):
            if p.is_file():
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        self.tmp.cleanup()

    def open(self):
        return sup.open_workspace(self.root, out=self.lines.append, today=DAY)

    def record(self, title="First review", date="2026-12-01", points=(), actions=(), channel="meeting"):
        self.assertEqual(self.ws.new(title, channel, date, who="the supervisor; both students",
                                     notes_from="typed by a student"), 0)
        p = self.root / "log" / "meetings" / f"{date}-{sup.slug(title)}.md"
        t = p.read_text(encoding="utf-8")
        t = t.replace("## Actions", "".join(f"- {x}\n" for x in points) + "\n## Actions")
        t += "".join(sup.row_line(list(a)) + "\n" for a in actions)
        p.write_text(t, encoding="utf-8")
        return p

    def check(self):
        self.lines.clear()
        rc = self.ws.check()
        return rc, "\n".join(self.lines)


class Records(Base):
    def test_new_never_overwrites_and_logs(self):
        p = self.record()
        self.assertTrue(p.name.startswith("2026-12-01-first-review"))
        self.assertEqual(self.ws.new("First review", "meeting", "2026-12-01"), 1)
        log = (self.root / "log" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## 2026-12-03", log)
        self.assertIn("Record of the exchange of 2026-12-01 (meeting)", log)

    def test_new_rejects_a_bad_channel_or_date(self):
        with self.assertRaises(ValueError):
            self.ws.new("x", "chat", "2026-12-01")
        with self.assertRaises(ValueError):
            self.ws.new("x", "email", "1 Dec")

    def test_points_and_actions_are_read(self):
        p = self.record(points=["Eight pages. → S1", "Italics? → Q1, Q2", "Fine. -> no rule", "Plain point"],
                        actions=[("Cut Chapter 1", "both", "2026-12-08", "no"), ("Fix refs", "A", "", "2026-12-02")])
        r = sup.read_record(p)
        self.assertEqual([x[2] for x in r.points], [["S1"], ["Q1", "Q2"], [], []])
        self.assertEqual(len(r.actions), 2)
        self.assertFalse(sup.action_done(r.actions[0][1]))
        self.assertTrue(sup.action_done(r.actions[1][1]))
        self.assertEqual(r.date, dt.date(2026, 12, 1))
        self.assertEqual(r.title, "First review")


class Rules(Base):
    def test_add_replace_withdraw_and_check(self):
        p = self.record(points=["Eight pages for Chapter 1. → S1", "Keep tables whole. → S2"])
        self.ws.rule_add("Chapter 1 stays within eight pages.", "write, report", "people", p.stem)
        self.ws.rule_add("No table is split.", "report", "report.keep_tables_whole = true", p.name)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        p2 = self.record("Second review", "2026-12-08", points=["Ten pages are fine. → S3", "Splits are ok. → no rule"])
        self.ws.rule_replace("S1", "Chapter 1 stays within ten pages.", p2.stem)
        self.ws.rule_withdraw("S2", p2.stem)
        rules = {r.id: r for r in self.ws.supervisor.read()}
        self.assertEqual(rules["S1"].status, "replaced by S3 (2026-12-08)")
        self.assertTrue(rules["S2"].status.startswith("withdrawn (2026-12-08"))
        self.assertEqual(rules["S3"].applies, "write, report")      # kept from the rule it replaces
        self.assertEqual([r.id for r in self.ws.all_rules() if r.active], ["S3"])
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        with self.assertRaises(ValueError):
            self.ws.rule_replace("S1", "again", p2.stem)          # not active any more

    def test_ids_are_never_reused(self):
        p = self.record(points=["a → S1", "b → S2"])
        self.ws.rule_add("a", "all", "people", p.stem)
        self.ws.rule_withdraw("S1", p.stem)
        self.ws.rule_add("b", "all", "people", p.stem)
        self.assertEqual([r.id for r in self.ws.supervisor.read()], ["S1", "S2"])

    def test_bad_arguments_are_refused(self):
        p = self.record()
        for applies, check in (("writing", "people"), ("write", "a person"), ("write", "report.colour = blue x"),
                               ("", "people")):
            with self.assertRaises(ValueError, msg=(applies, check)):
                self.ws.rule_add("x", applies, check, p.stem)
        with self.assertRaises(ValueError):
            self.ws.rule_add("x", "write", "people", "2026-12-09-no-such-record")

    def test_check_finds_broken_links(self):
        p = self.record(points=["A rule. → S1", "Another. → S9", "Ask. → Q4"])
        self.ws.rule_add("A rule.", "write", "people", p.stem)
        self.ws.rule_add("Not in the record.", "write", "people", p.stem)
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("→ S9, but there is no rule S9", out)
        self.assertIn("→ Q4, but there is no question Q4", out)
        self.assertIn("S2: comes from 2026-12-01-first-review, but no point there ends in → S2", out)

    def test_check_finds_bad_fields(self):
        p = self.record()
        t = p.read_text(encoding="utf-8").replace("**Channel:** meeting", "**Channel:** chat")
        t = t.replace("**Who:** the supervisor; both students", "**Who:** (fill in)")
        p.write_text(t, encoding="utf-8")
        rc, out = self.check()
        self.assertIn("**Channel:** is one of", out)
        self.assertIn("**Who:** is not filled in", out)
        self.assertIn("`## What was said` has no points", out)

    def test_rules_for_a_skill(self):
        p = self.record(points=["a → S1", "b → S2"])
        self.ws.rule_add("For writing.", "write", "people", p.stem)
        self.ws.rule_add("For everything.", "all", "people", p.stem)
        self.ws.rule_add("Our palette.", "report", "people", "2026-12-02: we chose it", project=True)
        self.lines.clear()
        self.ws.rules_for("report")
        out = "\n".join(self.lines)
        self.assertIn("For everything.", out)
        self.assertIn("Our palette.", out)
        self.assertNotIn("For writing.", out)
        with self.assertRaises(ValueError):
            self.ws.rules_for("writer")


class Settings(Base):
    def test_apply_a_nested_and_a_top_level_setting(self):
        p = self.record(points=["One design. → S1", "Wider figures. → S2"])
        self.ws.rule_add("Every table: Grid Table 4 - Accent 1.", "report",
                         "report.table_design.style = Grid Table 4 - Accent 1", p.stem)
        self.ws.rule_add("Figures at 90%.", "report", "report.figure_width = 0.9", p.stem)
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("thesis.yaml does not set it", out)
        self.assertIn("thesis.yaml has 0.95", out)
        self.ws.apply("S1")
        self.ws.apply("S2")
        y = (self.root / "thesis.yaml").read_text(encoding="utf-8")
        self.assertIn("  table_design:\n    style: Grid Table 4 - Accent 1\n", y)
        self.assertIn("  figure_width: 0.9             # share of the text width", y)
        self.assertIn("  keep_tables_whole: true        # a table's", y)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.lines.clear()
        self.assertEqual(self.ws.apply("S1"), 0)
        self.assertIn("already matches", "\n".join(self.lines))

    def test_set_yaml_adds_a_missing_block(self):
        lines = sup.set_yaml(["pack: x"], ["keep_tables_whole"], "false")
        self.assertEqual(lines, ["pack: x", "", "report:", "  keep_tables_whole: false"])
        lines = sup.set_yaml(["report:", "  table_design:", "    style: A", "    options: {x: 1}"],
                             ["table_design", "style"], "B")
        self.assertEqual(lines, ["report:", "  table_design:", "    style: B", "    options: {x: 1}"])


class Questions(Base):
    def test_question_flow(self):
        self.ws.question("add", text="Italic venue names?")
        self.ws.question("add", text="Part A deadline?")
        sent = self.record("Chapters sent", "2026-11-30", points=["Sent v05 with Q1 and Q2. → Q1, Q2"], channel="sent")
        self.ws.question("asked", "Q1", record=sent.stem)
        ans = self.record("Voice notes", "2026-12-01", points=["Keep the italics. → Q1, S1"], channel="voice")
        self.ws.rule_add("Keep italic venue names.", "report", "people", ans.stem)
        self.ws.question("answer", "Q1", record=ans.stem, rule="S1")
        self.ws.question("drop", "Q2")
        qs = {q.id: q for q in self.ws.questions.read()}
        self.assertEqual((qs["Q1"].status, qs["Q1"].asked, qs["Q1"].answer),
                         ("answered", sent.stem, f"{ans.stem} → S1"))
        self.assertEqual(qs["Q2"].status, "dropped")
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        with self.assertRaises(ValueError):
            self.ws.question("answer", "Q1", record=ans.stem, rule="S7")
        with self.assertRaises(ValueError):
            self.ws.question("asked", "Q9", record=sent.stem)

    def test_pipes_in_text_survive(self):
        self.ws.question("add", text="Is A | B fine?")
        self.assertEqual(self.ws.questions.read()[0].text, "Is A | B fine?")

    def test_open_items(self):
        self.ws.question("add", text="Open one?")
        self.record(actions=[("Cut Chapter 1", "both", "2026-12-08", "no")])
        qs, acts = self.ws.open_items()
        self.assertEqual((len(qs), len(acts)), (1, 1))


class Keep(Base):
    def test_keep_a_returned_file(self):
        p = self.record(points=["Comments on Chapter 1. → no rule"], channel="comments")
        f = Path(self.tmp.name) / "returned.docx"
        f.write_bytes(b"not really a docx")
        self.assertEqual(self.ws.keep(f, p.stem), 0)
        kept = p.with_suffix("") / "returned.docx"
        self.assertTrue(kept.exists())
        self.assertFalse(os.access(kept, os.W_OK))
        self.assertIn(sup.sha256(kept), p.read_text(encoding="utf-8"))
        self.assertEqual(self.ws.keep(f, p.stem), 1)                   # never overwrites
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        os.chmod(kept, stat.S_IWRITE | stat.S_IREAD)
        kept.write_bytes(b"changed")
        (p.with_suffix("") / "stray.txt").write_text("x", encoding="utf-8")
        rc, out = self.check()
        self.assertIn("returned.docx CHANGED", out)
        self.assertIn("stray.txt: not listed", out)


class Progress(Base):
    def test_week_facts_and_skeleton(self):
        self.ws.log("Drafted Section 1.2 (`drafts/ch1_introduction.md`).")
        (self.root / "drafts").mkdir()
        (self.root / "drafts" / "ch1_introduction.md").write_text(
            "# Chapter 1\n\nText.\n\n## Changes\n\n- 2026-12-02: section 1.2 drafted.\n- 2026-11-20: outline.\n",
            encoding="utf-8")
        p = self.record(points=["a → S1"], actions=[("Cut Chapter 1", "both", "2026-12-08", "no")])
        self.ws.rule_add("a", "all", "people", p.stem)
        self.ws.question("add", text="Deadline?")
        wk, start, end, facts = self.ws.week_facts("2026-W49")
        self.assertEqual((wk, start, end), ("2026-W49", dt.date(2026, 11, 30), dt.date(2026, 12, 6)))
        done = "\n".join(facts["done"])
        self.assertIn("section 1.2 drafted. (`drafts/ch1_introduction.md`, 2026-12-02)", done)
        self.assertNotIn("outline", done)
        self.assertIn("(log/CHANGELOG.md, 2026-12-03)", done)
        self.assertTrue(any("rule S1" in f for f in facts["meetings"]))
        self.assertTrue(any("question Q1 (open)" in f for f in facts["open"]))
        self.assertTrue(any("Cut Chapter 1" in f for f in facts["open"]))
        self.assertEqual(self.ws.week_facts("2026-W48")[3]["done"], [])
        self.assertEqual(self.ws.progress("2026-W49", write=True), 0)
        pf = self.root / "log" / "progress" / "2026-W49.md"
        self.assertIn("## Open questions and actions", pf.read_text(encoding="utf-8"))
        self.assertEqual(self.ws.progress("2026-W49", write=True), 1)  # never overwrites
        rc, out = self.check()
        self.assertIn("a section is not written yet", out)
        pf.write_text("# Progress\n\n## Done\n\n- Drafted Section 1.2 (`drafts/ch1_introduction.md`).\n"
                      "- Worked hard on things.\n\n## Meetings and rules\n\n- One.\n\n"
                      "## Open questions and actions\n\n- Q1.\n\n## Next\n\n- More.\n\n## Blocked\n\n- Nothing.\n",
                      encoding="utf-8")
        rc, out = self.check()
        self.assertIn("gives no evidence: - Worked hard on things.", out)
        self.assertNotIn("Drafted Section 1.2", out)

    def test_a_past_week_shows_things_as_they_stood(self):
        early = sup.open_workspace(self.root, out=self.lines.append, today=dt.date(2026, 11, 25))   # 2026-W48
        early.question("add", text="Asked in week 48?")
        p = self.record("Old meeting", "2026-11-24", points=["x → no rule"],
                        actions=[("Due in week 48", "both", "2026-11-27", "2026-12-02"),
                                 ("Due later", "both", "2026-12-20", "no")])
        later = self.record("Answer", "2026-12-02", points=["Yes. → Q1"], actions=[("Added in week 49", "A", "", "no")])
        self.ws.question("answer", "Q1", record=later.stem)
        self.ws.question("add", text="Added in week 49?")
        facts = self.ws.week_facts("2026-W48")[3]
        opened = "\n".join(facts["open"])
        self.assertIn("question Q1 (open): Asked in week 48?", opened)
        self.assertNotIn("Q2", opened)                                   # added after the week
        self.assertIn("Due in week 48 (who: both; by: 2026-11-27) LATE", opened)   # done only in week 49
        self.assertIn("Due later", opened)
        self.assertNotIn("Added in week 49", opened)
        self.assertFalse(any("Record of the exchange" in f for f in facts["done"]))
        w49 = self.ws.week_facts("2026-W49")[3]
        self.assertTrue(any("action from 2026-11-24-old-meeting done: Due in week 48" in f for f in w49["done"]))
        self.assertTrue(any(f.startswith("question Q1 answered in 2026-12-02-answer") for f in w49["meetings"]))
        self.assertTrue(any(f.startswith("Question Q2 added") for f in w49["meetings"]))

    def test_git_commits_are_facts(self):
        try:
            subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git is not available")
        env = {**os.environ, "GIT_AUTHOR_DATE": "2026-12-02T10:00:00", "GIT_COMMITTER_DATE": "2026-12-02T10:00:00"}
        git = ["git", "-C", str(self.root), "-c", "user.name=Student One", "-c", "user.email=one@example.org"]
        subprocess.run(git + ["add", "-A"], check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "Draft Section 1.2"], check=True, capture_output=True, env=env)
        facts = self.ws.week_facts("2026-W49")[3]["done"]
        self.assertTrue(any("by Student One, 2026-12-02: Draft Section 1.2" in f for f in facts), facts)

    def test_week_parsing(self):
        self.assertEqual(sup.week_range("2026-W1")[0], "2026-W01")
        with self.assertRaises(ValueError):
            sup.week_range("week 49")


class Update(Base):
    def run_kit(self, fn, **kw):
        buf = Out()
        with contextlib.redirect_stdout(buf):
            rc = fn(argparse.Namespace(workspace=str(self.root), **kw))
        return rc, buf.getvalue()

    def test_update_an_older_workspace(self):
        (self.root / "rules" / "supervisor.md").write_text(OLD_SUPERVISOR, encoding="utf-8")
        (self.root / "rules" / "project.md").write_text(OLD_PROJECT, encoding="utf-8")
        for rel in ("log/questions.md", "log/meetings/README.md"):
            (self.root / rel).unlink()
        rc, out = self.run_kit(kit.cmd_update, dry_run=True, brief=False, set_version=False)
        self.assertIn("would add log/questions.md", out)
        self.assertIn("would add the columns Applies to, Check and Status to rules/supervisor.md, keeping its 2 rows",
                      out)
        self.assertFalse((self.root / "log" / "questions.md").exists())
        rc, out = self.run_kit(kit.cmd_update, dry_run=False, brief=False, set_version=True)
        self.assertEqual(rc, 0, out)
        for rel in ("log/questions.md", "log/meetings/README.md", "log/progress", "ideas/README.md",
                    "experiments/plan.md", "experiments/runs", "data/datasets.yaml", "code/figures"):
            self.assertTrue((self.root / rel).exists(), rel)
        self.assertIn("data/*", (self.root / ".gitignore").read_text(encoding="utf-8"))
        ws = self.open()
        rules = ws.supervisor.read()
        self.assertEqual([(r.id, r.applies, r.check, r.source, r.status) for r in rules],
                         [("S1", "all", "people", "Meeting, 2026-11-08", "active"),
                          ("S2", "all", "people", "Email, 2026-11-30", "active")])
        self.assertTrue(ws.supervisor.is_current())
        self.assertEqual(ws.project.read(), [])
        text = (self.root / "rules" / "supervisor.md").read_text(encoding="utf-8")
        self.assertIn("Rules the supervisor set, one per line", text)       # the students' text is kept
        self.assertIn("- **Applies to:**", text)
        self.assertIn(f"kit_version: {kit.kit_version()}", (self.root / "thesis.yaml").read_text(encoding="utf-8"))
        self.assertIn("Workspace updated with kit", (self.root / "log" / "CHANGELOG.md").read_text(encoding="utf-8"))
        (self.root / "AGENTS.md").write_text("# An old brief\n\n`/thesis:write`\n", encoding="utf-8")
        rc, out = self.run_kit(kit.cmd_update, dry_run=False, brief=False, set_version=False)
        self.assertIn("nothing to add", out)
        self.assertIn("AGENTS.md (the brief for agents) predates this kit's skills", out)
        rc, out = self.run_kit(kit.cmd_update, dry_run=False, brief=True, set_version=False)
        self.assertIn("`/thesis:supervisor`", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(len(list((self.root / ".cache").glob("AGENTS.md.*.bak"))), 1)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("is not a record in log/meetings/", out)            # a note, not a failure

    def test_status_reports_the_supervisor_layer(self):
        p = self.record(points=["a → S1"], actions=[("Cut", "both", "2026-12-08", "no")])
        self.ws.rule_add("a", "all", "people", p.stem)
        sw = self.open()
        out = "\n".join(kit.supervisor_status(sw))
        self.assertIn("supervisor: 1 record, last 2026-12-01 (meeting): First review", out)
        self.assertIn("rules: 1 active (1 checked by people)", out)
        self.assertIn("actions not done: 1", out)


class Demo(unittest.TestCase):
    """The demo thesis's fictional records, rules, questions and summary pass the check, offline."""

    def test_demo_supervisor_layer(self):
        import shutil
        demo = KIT / "examples" / "demo-thesis"
        if not (demo / "log" / "meetings").exists():
            self.skipTest("the demo has no records yet")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for sub in ("rules", "log", "drafts", "sources", "ideas", "notes"):
                if (demo / sub).exists():
                    shutil.copytree(demo / sub, root / sub, ignore=shutil.ignore_patterns("papers"))
            (root / "thesis.yaml").write_text(THESIS_YAML, encoding="utf-8")
            lines = []
            ws = sup.open_workspace(root, out=lines.append, today=dt.date(2026, 12, 7))
            self.assertEqual(ws.check(), 1)                                 # S5's setting is not applied yet
            self.assertIn("S5 wants `report.table_design.style = Grid Table 4 - Accent 1`", "\n".join(lines))
            ws.apply("S5")
            lines.clear()
            self.assertEqual(ws.check(), 0, "\n".join(lines))
            self.assertIn("records: 3; rules: 6 (5 active); questions: 3 (1 open); progress summaries: 1",
                          "\n".join(lines))
            facts = ws.week_facts("2026-W49")[3]
            self.assertEqual(len(facts["open"]), 2)
            self.assertTrue(any("14 literature searches" in f for f in facts["done"]))


class Guard(unittest.TestCase):
    def deny(self, tool, cwd, **ti):
        res = subprocess.run([sys.executable, str(KIT / "hooks" / "guard.py")], capture_output=True, text=True,
                             input=json.dumps({"tool_name": tool, "tool_input": ti, "cwd": str(cwd)}))
        return "deny" in res.stdout

    def test_returned_files_are_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "thesis.yaml").write_text("pack: x\n", encoding="utf-8")
            kept = root / "log" / "meetings" / "2026-12-01-review" / "returned.pdf"
            record = root / "log" / "meetings" / "2026-12-01-review.md"
            self.assertTrue(self.deny("Write", root, file_path=str(kept)))
            self.assertFalse(self.deny("Edit", root, file_path=str(record)))
            self.assertTrue(self.deny("Bash", root, command="rm log/meetings/2026-12-01-review/returned.pdf"))
            self.assertTrue(self.deny("Bash", root, command="echo x > log/meetings/2026-12-01-review/a.txt"))
            self.assertFalse(self.deny("Bash", root, command="cat log/meetings/2026-12-01-review/notes.txt"))
            self.assertFalse(self.deny("Bash", root, command="rm log/meetings/old.md"))


if __name__ == "__main__":
    unittest.main()

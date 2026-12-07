"""Experiments (experiments.py): the plan, datasets, runs, tables and the check, in scratch workspaces.

    py -m unittest discover -s engine/tests
"""
import datetime as dt
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import experiments as ex  # noqa: E402
import supervisor as sup  # noqa: E402

DAY = dt.date(2026, 12, 10)
THESIS_YAML = "kit_version: 0.5.0\npack: liu-mcce\ntemplate: cce-2025-2026\npart: B\nstage: write\n"
# A run's command: writes the metrics it is given, from the seed, into $THESIS_RUN_DIR.
SCRIPT = """import json, os, sys
seed = int(os.environ.get("THESIS_SEED", "0"))
base = {"pca": 0.90, "threshold": 0.70}[os.environ["THESIS_METHOD"]]
if "--fail" in sys.argv:
    print("boom"); sys.exit(3)
print("running", os.environ["THESIS_EXPERIMENT"], os.environ["THESIS_SPLIT"])
json.dump({"f1": base + seed / 100, "precision": base + 0.05}, open(os.path.join(os.environ["THESIS_RUN_DIR"], "metrics.json"), "w"))
"""


def filled_plan(data="`flows`", decides="validation"):
    return f"""{ex.PLAN_HEAD}
## E1. Unsupervised against a threshold

- **Question:** RQ1
- **Hypothesis:** PCA finds more attacks than a threshold.
- **Data:** {data}
- **Split:** 60/20/20 by time
- **Baselines:** `threshold`: the 99th percentile of bytes
- **Method:** `pca`: four components
- **Metrics:** `f1`, `precision`
- **Seeds:** 0, 1, 2
- **Decides on:** {decides}
- **Answers the question if:** pca's F1 is higher on all seeds

### Changes

"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "ws"
        (self.root / "drafts").mkdir(parents=True)
        (self.root / "log").mkdir()
        (self.root / "thesis.yaml").write_text(THESIS_YAML, encoding="utf-8")
        for p, text in ex.make_files(self.root, {}):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        (self.root / "code").mkdir()
        (self.root / "code" / "run.py").write_text(SCRIPT, encoding="utf-8")
        (self.root / "data" / "flows.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        self.lines = []
        self.ex = ex.Experiments(sup.open_workspace(self.root, out=self.lines.append, today=DAY))

    def tearDown(self):
        for p in self.root.rglob("*"):
            if p.is_file():
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        self.tmp.cleanup()

    def ready(self, **kw):
        (self.root / "experiments" / "plan.md").write_text(filled_plan(**kw), encoding="utf-8")
        self.ex.dataset_add("flows", [Path("data/flows.csv")], "made by a script", "none (synthetic)", "no")

    def run_(self, method="pca", seed=0, split="test", fail=False):
        cmd = [sys.executable, "code/run.py"] + (["--fail"] if fail else [])
        return self.ex.run("E1", method, cmd, seed=seed, split=split)

    def check(self):
        self.lines.clear()
        rc = self.ex.check()
        return rc, "\n".join(self.lines)

    def draft(self, text):
        (self.root / "drafts" / "ch7.md").write_text("# Chapter 7\n\n" + text + "\n", encoding="utf-8")


class Plan(Base):
    def test_plan_skeleton_and_unfilled_fields(self):
        self.assertEqual(self.ex.add_plan("First", "RQ1"), 0)
        self.assertEqual(self.ex.add_plan("Second"), 0)
        entries = self.ex.plan()
        self.assertEqual([e.eid for e in entries], ["E1", "E2"])
        self.assertEqual(entries[0].get("Question"), "RQ1")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("plan E1: `Hypothesis` is not filled in", out)
        self.assertIn("plan E2: `Question` is not filled in", out)
        self.assertIn("Experiment E1 planned", (self.root / "log" / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_entry_names_and_seeds(self):
        self.ready()
        e = self.ex.entry("e1")
        self.assertEqual(e.methods, ["threshold", "pca"])
        self.assertEqual(e.metrics, ["f1", "precision"])
        self.assertEqual(e.seeds, [0, 1, 2])
        self.assertEqual(e.datasets, ["flows"])

    def test_a_metric_or_dataset_named_in_the_method_is_no_method(self):
        plan = self.root / "experiments" / "plan.md"
        self.ready()
        plan.write_text(plan.read_text(encoding="utf-8").replace(
            "`pca`: four components", "`pca`: four components, chosen by its `f1` on `flows`"), encoding="utf-8")
        self.assertEqual(self.ex.entry("e1").methods, ["threshold", "pca"])

    def test_choices_on_test_and_unknown_dataset(self):
        self.ready(data="`other`", decides="test")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("dataset `other` is not in", out)
        self.assertIn("choices are made on the test split", out)


class Datasets(Base):
    def test_register_hash_and_change(self):
        self.ready()
        d = self.ex.datasets()[0]
        self.assertEqual(d["files"][0]["sha256"], sup.sha256(self.root / "data" / "flows.csv"))
        self.assertFalse(d["personal_data"])
        with self.assertRaises(ValueError):
            self.ex.dataset_add("flows", [Path("data/flows.csv")], "x", "y", "no")
        self.assertEqual(self.check()[0], 0)
        (self.root / "data" / "flows.csv").write_text("changed\n", encoding="utf-8")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("changed since it was registered", out)

    def test_personal_data_is_flagged(self):
        self.ex.dataset_add("people", [Path("data/flows.csv")], "a survey", "own", "yes")
        self.assertTrue(any("personal data" in x for x in self.lines))
        self.assertIn("Chapter 5", self.check()[1])


class Runs(Base):
    def test_run_records_everything_read_only(self):
        self.ready()
        self.assertEqual(self.run_(seed=1), 0)
        run = self.ex.runs()[0]
        self.assertEqual(run.name, "2026-12-10-e1-pca-s1")
        self.assertAlmostEqual(run.metrics["f1"], 0.91)
        self.assertEqual(run.info["status"], "ok")
        self.assertEqual(run.info["seed"], 1)
        self.assertEqual(list(run.info["data"]), ["data/flows.csv"])
        self.assertIn("python", run.info["environment"])
        self.assertIn("running E1 test", (run.folder / "log.txt").read_text(encoding="utf-8"))
        self.assertNotIn(b"\r\n", (run.folder / "log.txt").read_bytes())   # LF on every computer
        self.assertFalse(os.stat(run.folder / "run.yaml").st_mode & stat.S_IWRITE)
        self.assertEqual(self.run_(seed=1), 0)
        self.assertEqual(self.ex.runs()[1].name, "2026-12-10-e1-pca-s1-2")

    def test_failed_run_is_kept(self):
        self.ready()
        self.assertEqual(self.run_(fail=True), 1)
        run = self.ex.runs()[0]
        self.assertEqual(run.status, "failed")
        self.assertFalse(run.counted)
        self.assertIn("boom", (run.folder / "log.txt").read_text(encoding="utf-8"))
        self.assertEqual(self.check()[0], 0)

    def test_unknown_method_is_refused(self):
        self.ready()
        with self.assertRaises(ValueError):
            self.ex.run("E1", "svm", [sys.executable, "code/run.py"])
        with self.assertRaises(ValueError):
            self.ex.run("E9", "pca", [sys.executable, "code/run.py"])

    def test_import_marks_the_unknown(self):
        self.ready()
        m = self.root / "colab.json"
        m.write_text(json.dumps({"f1": 0.88}), encoding="utf-8")
        self.assertEqual(self.ex.import_run("E1", "pca", m, seed=2, where="a cloud notebook"), 0)
        run = self.ex.runs()[0]
        self.assertEqual(run.name, "2026-12-10-e1-pca-s2")
        self.assertEqual(run.info["environment"], "unknown")
        self.assertEqual(run.info["code"]["commit"], "unknown")
        self.assertEqual(run.info["where"], "a cloud notebook")

    def test_exclude_keeps_the_run(self):
        self.ready()
        self.run_()
        name = self.ex.runs()[0].name
        self.assertEqual(self.ex.exclude(name, "wrong split file"), 0)
        self.assertEqual(self.ex.exclude(name, "again"), 1)
        run = self.ex.runs()[0]
        self.assertFalse(run.counted)
        self.assertEqual(run.excluded["reason"], "wrong split file")
        with self.assertRaises(ValueError):
            self.ex.exclude("nope", "x")

    def test_test_before_validation_is_noted(self):
        self.ready()
        self.run_(split="test")
        r = self.ex.runs()[0]
        info = dict(r.info, started="2000-01-01T09:00:00")
        os.chmod(r.folder / "run.yaml", stat.S_IWRITE | stat.S_IREAD)
        (r.folder / "run.yaml").write_text(ex.yaml.safe_dump(info), encoding="utf-8")
        self.run_(split="validation")
        self.assertIn("came before the last validation run", self.check()[1])


class Results(Base):
    def setUp(self):
        super().setUp()
        self.ready()
        for s in (0, 1, 2):
            self.run_("pca", s)
            self.run_("threshold", s)

    def test_table_mean_and_spread(self):
        self.lines.clear()
        self.assertEqual(self.ex.table("E1", ["f1"], tid="7-1"), 0)
        out = "\n".join(self.lines)
        self.assertIn("<!-- RUNTABLE: E1 split=test metrics=f1 digits=3 -->", out)
        self.assertIn("[TABLE 7-1: caption=", out)
        self.assertIn("| threshold | 0.710 ± 0.010 | 3 |", out)
        self.assertIn("| pca | 0.910 ± 0.010 | 3 |", out)

    def test_a_generated_table_passes_and_an_edited_one_fails(self):
        self.lines.clear()
        self.ex.table("E1", ["f1", "precision"], tid="7-1")
        table = "\n".join(self.lines)
        self.draft(table)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("6 result(s)", out)
        self.draft(table.replace("0.910 ± 0.010", "0.930 ± 0.010"))
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("the table says '0.930 ± 0.010'", out)
        self.draft("\n".join(ln for ln in table.splitlines() if "threshold" not in ln))
        self.assertIn("has runs but no row", self.check()[1])

    def test_run_markers(self):
        name = self.ex.runs("E1")[0].name
        self.draft(f"PCA reached 0.91 [RUN: E1/pca f1 mean] ± 0.01 [RUN: E1/pca f1 std] over "
                   f"3 [RUN: E1/pca f1 n] seeds, 90% [RUN: {name} f1] on seed 0.")
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("4 result(s)", out)
        self.draft("PCA reached 0.95 [RUN: E1/pca f1 mean].")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("does not match", out)
        self.draft("PCA reached 0.9 [RUN: E1/svm f1].\n\nA marker [RUN: E1/pca f1] with no number.")
        out = self.check()[1]
        self.assertIn("no counted runs of E1 `svm`", out)
        self.assertIn("no number right before it", out)

    def test_excluded_run_cannot_be_cited(self):
        name = self.ex.runs("E1")[0].name
        self.ex.exclude(name, "bad")
        self.draft(f"It got 0.9 [RUN: {name} f1].")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("is excluded", out)

    def test_markers_in_comments_are_skipped(self):
        self.draft("<!-- an old note: 0.99 [RUN: E1/pca f1] -->\nText.")
        self.assertEqual(self.check()[0], 0)


class Claims(unittest.TestCase):
    def test_run_results_are_not_uncited_numbers(self):
        import claims
        text = ("# Chapter 7\n\nPCA reached 0.91 [RUN: E1/pca f1 mean] on 3 [RUN: E1/pca f1 n] seeds. "
                "It took 12 minutes.\n\n<!-- RUNTABLE: E1 split=test metrics=f1 digits=3 -->\n"
                "[TABLE 7-1: caption=Results]\n| Method | f1 | Runs |\n|---|---|---|\n| pca | 0.910 ± 0.010 | 3 |\n"
                "[/TABLE]\n\n| Plain | 5 |\n")
        res = claims.check_draft(text, claims.Sources(Path("."), Path(".")))
        self.assertEqual(res.runs, 3)
        uncited = [n.raw for _, ns in res.uncited for n in ns]
        self.assertEqual(sorted(uncited), ["12", "5"])
        self.assertIn("3 result(s) traced to recorded runs", "\n".join(claims.draft_report("ch7", res)))


class PlaceDraft(unittest.TestCase):
    def test_run_markers_dropped_and_open_places_refused(self):
        import place_draft
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ch7.md"
            p.write_text("# Chapter 7\n\n-->\n\nPCA reached 0.91 [RUN: E1/pca f1 mean] on the test split.\n\n"
                         "## Notes\n\n- [AUTHORS: a note after the text is fine]\n", encoding="utf-8")
            blocks = place_draft.parse_draft(p)
            text = "".join(s for kind, s in blocks[0]["segs"] if kind == "text")
            self.assertEqual(text, "PCA reached 0.91 on the test split.")
            p.write_text("# Chapter 7\n\n-->\n\nThe result: [AUTHORS: result of E2].\n", encoding="utf-8")
            with self.assertRaises(ValueError) as e:
                place_draft.parse_draft(p)
            self.assertIn("line 5", str(e.exception))


class Guard(unittest.TestCase):
    def deny(self, tool, cwd, **ti):
        import subprocess
        hook = Path(__file__).resolve().parents[2] / "hooks" / "guard.py"
        res = subprocess.run([sys.executable, str(hook)], capture_output=True, text=True,
                             input=json.dumps({"tool_name": tool, "tool_input": ti, "cwd": str(cwd)}))
        return "deny" in res.stdout

    def test_recorded_runs_are_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "thesis.yaml").write_text("pack: x\n", encoding="utf-8")
            metrics = root / "experiments" / "runs" / "2026-12-10-e1-pca-s0" / "metrics.json"
            self.assertTrue(self.deny("Write", root, file_path=str(metrics)))
            self.assertFalse(self.deny("Edit", root, file_path=str(root / "experiments" / "plan.md")))
            self.assertTrue(self.deny("Bash", root, command="rm -r experiments/runs/2026-12-10-e1-pca-s0/"))
            self.assertTrue(self.deny("Bash", root,
                                      command="echo {} > experiments/runs/2026-12-10-e1-pca-s0/metrics.json"))
            self.assertFalse(self.deny("Bash", root, command="cat experiments/runs/2026-12-10-e1-pca-s0/log.txt"))


class Helpers(unittest.TestCase):
    def test_matches_at_printed_precision(self):
        self.assertTrue(ex.matches("0.91", 0.9137))
        self.assertFalse(ex.matches("0.92", 0.9137))
        self.assertTrue(ex.matches("91", 91.4))

    def test_same_cell(self):
        self.assertTrue(ex.same_cell("0.91 ± 0.01", "0.910 ± 0.010"))
        self.assertFalse(ex.same_cell("0.91", "0.910 ± 0.010"))
        self.assertTrue(ex.same_cell("3", "3"))

    def test_content_hash_is_blind_to_line_endings(self):
        with tempfile.TemporaryDirectory() as d:
            lf, crlf, png = Path(d, "lf.svg"), Path(d, "crlf.svg"), Path(d, "a.png")
            lf.write_bytes(b"<svg>\n<g/>\n</svg>\n")
            crlf.write_bytes(b"<svg>\r\n<g/>\r\n</svg>\r\n")
            self.assertEqual(sup.content_sha256(lf), sup.content_sha256(crlf))
            png.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            self.assertEqual(sup.content_sha256(png), sup.sha256(png))


if __name__ == "__main__":
    unittest.main()

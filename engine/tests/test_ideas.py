"""The ideas and proposal commands (ideas.py) in a scratch workspace, with the LIU pack.

    py -m unittest discover -s engine/tests
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from litfake import ENGINE  # noqa: E402

import catalogue  # noqa: E402
import ideas  # noqa: E402

DEMO = ENGINE.parent / "examples" / "demo-thesis"
CHECKS = ["AI is at its core", "Data, a simulator, or hardware is available", "A clear baseline to compare against",
          "A gap named in recent papers", "Doable by two students in about seven months"]
SEARCHES = """# Searches

| Date | Words | Filters | Shown | Found |
|---|---|---|---|---|
| 2026-12-06 | lightweight intrusion detection IoT gateway | publication_year=2022-2026, sort=cited | 10 | 900 |
| 2026-12-06 | unsupervised anomaly detection \\| smart home | publication_year=2022-2026, sort=recent | 10 | 700 |
"""
ROWS = [  # key, title, doi
    ("mirsky2018kitsune", "Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection",
     "10.14722/ndss.2018.23204"),
    ("garcia2020iot23", "IoT-23: A labeled dataset with malicious and benign IoT network traffic",
     "10.5281/zenodo.4743746"),
    ("nguyen2022realguard", "Realguard: A Lightweight Network Intrusion Detection System for IoT Gateways",
     "10.3390/s22020432"),
    ("white2021unsupervised", "Unsupervised One-Class Learning for Anomaly Detection on Home IoT Network Devices",
     "10.1109/cybersa52016.2021.9478248"),
]
BIB = """@inproceedings{mirsky2018kitsune,
  author = {Mirsky, Yisroel and Doitshman, Tomer and Elovici, Yuval and Shabtai, Asaf},
  title = {Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection},
  booktitle = {Proceedings of the Network and Distributed System Security Symposium (NDSS)},
  year = {2018},
  doi = {10.14722/ndss.2018.23204}
}
"""


def candidate(cid="C1", title="Lightweight intrusion detection on a home gateway", **over):
    f = {"Problem": "Home gateways cannot run heavy detectors.",
         "Method": "An ensemble of small autoencoders, trained without labels.",
         "Data": "IoT-23 [@garcia2020iot23].",
         "Baseline": "Kitsune [@mirsky2018kitsune].",
         "Gap": "No unsupervised detector measured for detection and cost on a gateway [@nguyen2022realguard].",
         "Feasibility": "A Raspberry Pi and public data.",
         "Novelty searches": "`lightweight intrusion detection IoT gateway` (most cited) and "
                             "`unsupervised anomaly detection | smart home` (most recent): none measured both on a "
                             "gateway. Limits: one index, these words."}
    f.update(over)
    scores = over.get("scores") or {}
    lines = [f"## {cid}. {title}", ""] + [f"- **{k}:** {v}" for k, v in f.items() if k != "scores"]
    lines += ["", "| Check | Score | Evidence |", "|---|---|---|"]
    lines += [f"| {c} | {scores.get(c, 'met')} | some evidence |" for c in CHECKS]
    return "\n".join(lines) + "\n"


HEAD = "# Topic candidates\n\n- **Domain or interest:** IoT security\n- **Chosen:** not yet\n\n"
RANKING = "## Ranking\n\n1. C1: closest to the gap.\n2. C2: second.\n3. C3: third.\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "thesis.yaml").write_text("pack: liu-mcce\ntemplate: cce-2025-2026\n", encoding="utf-8")
        (self.root / "sources").mkdir()
        (self.root / "log").mkdir()
        (self.root / "log" / "CHANGELOG.md").write_text("# Changelog\n\n## 2026-01-01\n\n- Created.\n",
                                                        encoding="utf-8")
        (self.root / "sources" / "searches.md").write_text(SEARCHES, encoding="utf-8")
        (self.root / "sources" / "references.bib").write_text(BIB, encoding="utf-8")
        cat = catalogue.Catalogue(self.root / "sources" / "catalogue.csv")
        for key, title, doi in ROWS:
            cat.upsert({"key": key, "status": "candidate", "title": title, "doi": doi, "year": "2020",
                        "authors": "White; Legg", "venue": "A Venue"})
        cat.save()
        self.lines = []
        self.ws = ideas.open_workspace(self.root, out=self.lines.append)

    def tearDown(self):
        self.tmp.cleanup()

    def out(self):
        return "\n".join(self.lines)

    def write_ideas(self, text):
        p = self.root / "ideas" / "candidates.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def check(self):
        self.lines.clear()
        rc = self.ws.check()
        return rc, self.out()


class New(Base):
    def test_new_makes_the_file_with_the_packs_checks(self):
        self.assertEqual(self.ws.new("Lightweight intrusion detection", interest="IoT security"), 0)
        self.assertEqual(self.ws.new("Device identification from traffic"), 0)
        text = (self.root / "ideas" / "candidates.md").read_text(encoding="utf-8")
        self.assertIn("- **Domain or interest:** IoT security", text)
        self.assertIn("- **Chosen:** not yet", text)
        self.assertIn("## C1. Lightweight intrusion detection", text)
        self.assertIn("## C2. Device identification from traffic", text)
        for c in CHECKS:
            self.assertEqual(text.count(f"| {c} | (met, unclear or not met) | (fill in) |"), 2)
        self.assertEqual(self.ws.new("lightweight  INTRUSION detection"), 1)   # same title
        self.assertIn("already in", self.out())

    def test_new_goes_before_the_ranking(self):
        self.write_ideas(HEAD + candidate() + "\n" + RANKING)
        self.ws.new("A second idea")
        text = (self.root / "ideas" / "candidates.md").read_text(encoding="utf-8")
        self.assertLess(text.index("## C2. A second idea"), text.index("## Ranking"))
        self.assertIn("1. C1: closest to the gap.", text)

    def test_the_skeleton_fails_the_check_with_grouped_findings(self):
        self.ws.new("Lightweight intrusion detection", interest="IoT security")
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("FAIL ideas/candidates.md C1: not filled in: Problem, Method, Data, Baseline, Gap, Feasibility, "
                      "Novelty searches", out)
        self.assertIn("not scored met, unclear or not met: 'AI is at its core'", out)
        self.assertIn("RESULT: FAIL", out)
        self.assertTrue(list((self.root / ".cache" / "audit").glob("ideas_*.md")))


class CheckCandidates(Base):
    def test_three_filled_candidates_pass(self):
        self.write_ideas(HEAD + candidate() + "\n" + candidate("C2", "Second") + "\n" + candidate("C3", "Third")
                         + "\n" + RANKING)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("RESULT: PASS", out)
        self.assertIn("no candidate chosen yet", out)

    def test_papers_and_searches_must_be_known(self):
        c = candidate(Gap="Open [@ghost2024x], see 10.1000/unknown.1 and arXiv:2401.00001 and W1234567890.",
                      **{"Novelty searches": "`a search never run`"})
        self.write_ideas(HEAD + c)
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("[@ghost2024x] is not in the catalogue", out)
        self.assertIn("DOI 10.1000/unknown.1 is not in the catalogue", out)
        self.assertIn("arXiv:2401.00001 is not in the catalogue", out)
        self.assertIn("W1234567890 is not in the catalogue", out)
        self.assertIn("the search `a search never run` is not in sources/searches.md", out)
        self.assertIn("WARN ideas/candidates.md C1: one novelty search", out)

    def test_options_and_whole_commands_in_the_novelty_searches(self):
        """An option in backticks is not a search; a whole command names its words (found in
        the v0.3 install test, where `--in titles` was reported as a search never run)."""
        c = candidate(**{"Novelty searches":
                         "`lightweight intrusion detection IoT gateway` (most cited), then again with `--in titles`; "
                         "`py lit.py search \"unsupervised anomaly detection | smart home\" --sort recent -n 10`."})
        self.write_ideas(HEAD + c)
        rc, out = self.check()
        self.assertNotIn("--in titles", out)
        self.assertNotIn("is not in sources/searches.md", out)
        self.assertNotIn("one novelty search", out)
        self.assertEqual(ideas.novelty_runs("`-n 10` and `lit.py search “a  B” --in titles`"), ["a b"])

    def test_a_doi_in_the_catalogue_is_known(self):
        c = candidate(Data="IoT-23, DOI 10.5281/zenodo.4743746.", Baseline="Kitsune, https://doi.org/10.14722/NDSS.2018.23204.")
        self.write_ideas(HEAD + c)
        rc, out = self.check()
        self.assertNotIn("not in the catalogue", out)

    def test_scores_and_evidence(self):
        c = candidate(scores={"AI is at its core": "yes", "A clear baseline to compare against": "not met"})
        c = c.replace("| A gap named in recent papers | met | some evidence |", "| A gap named in recent papers | met |  |")
        c = c.replace("| Doable by two students in about seven months | met | some evidence |\n", "")
        c = c.replace("| Check | Score | Evidence |\n|---|---|---|\n",
                      "| Check | Score | Evidence |\n|---|---|---|\n| Fun to do | met | we like it |\n")
        self.write_ideas(HEAD + c)
        rc, out = self.check()
        self.assertIn("not scored met, unclear or not met: 'AI is at its core'", out)
        self.assertIn("no evidence: 'A gap named in recent papers'", out)
        self.assertIn("the check 'Doable by two students in about seven months' has no row", out)
        self.assertIn("WARN ideas/candidates.md C1: rows that are not the pack's checks: Fun to do", out)
        self.assertIn("INFO ideas/candidates.md C1: flagged, does not meet: A clear baseline to compare against", out)

    def test_a_gap_must_cite_its_sources(self):
        self.write_ideas(HEAD + candidate(Gap="Nobody measured it on a gateway."))
        rc, out = self.check()
        self.assertIn("the gap names no source", out)

    def test_no_novelty_claims(self):
        self.write_ideas(HEAD + candidate(Problem="A novel problem that has not been studied, "
                                                  "unlike “A Novel Detector” [@mirsky2018kitsune]."))
        rc, out = self.check()
        self.assertIn("says 'has not been studied', 'novel'", out)
        self.assertEqual(out.count("says '"), 1)          # the quoted title is not the writer's claim

    def test_count_ranking_and_choice(self):
        self.write_ideas(HEAD + candidate() + "\n" + candidate("C2", "Second"))
        rc, out = self.check()
        self.assertIn("2 candidates: ideate keeps three to five", out)
        self.assertIn("no '## Ranking' section", out)
        self.write_ideas(HEAD.replace("not yet", "C7 (2026-12-06)") + candidate() + "\n" + candidate("C2", "Second")
                         + "\n## Ranking\n\n1. C2\n")
        rc, out = self.check()
        self.assertIn("the chosen candidate C7 does not exist", out)
        self.assertIn("the ranking leaves out C1", out)
        self.assertNotIn("ideate keeps three to five", out)   # once chosen, the count does not matter


class Choose(Base):
    def test_choose_records_the_choice_and_logs_it(self):
        self.write_ideas(HEAD + candidate(scores={"Doable by two students in about seven months": "not met"}))
        self.assertEqual(self.ws.choose("c1"), 0)
        text = (self.root / "ideas" / "candidates.md").read_text(encoding="utf-8")
        today = ideas.TODAY.isoformat()
        self.assertIn(f"- **Chosen:** C1, Lightweight intrusion detection on a home gateway ({today})", text)
        self.assertNotIn("not yet", text)
        log = (self.root / "log" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue(log.endswith(f"## {today}\n\n- Topic chosen by the students: C1, Lightweight intrusion "
                                     f"detection on a home gateway (`ideas/candidates.md`).\n"), log)
        self.assertIn("Confirm it with the supervisor", self.out())
        self.ws.choose("C1")                               # the same day: one heading, two lines
        log = (self.root / "log" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(log.count(f"## {today}"), 1)
        self.assertEqual(self.ws.choose("C9"), 1)


class Summary(Base):
    def setUp(self):
        super().setUp()
        self.write_ideas(HEAD + candidate() + "\n" + candidate("C2", "Second") + "\n" + candidate("C3", "Third")
                         + "\n" + RANKING)

    def test_summary_skeleton_from_the_pack(self):
        self.assertEqual(self.ws.summary("C1"), 0)
        p = self.root / "ideas" / "lightweight-intrusion-detection-on-a-home-gateway.md"
        text = p.read_text(encoding="utf-8")
        y1 = ideas.TODAY.year
        for s in ("Problem", "Gap", "ML method", "Data", "Preliminary approach"):
            self.assertIn(f"## {s}\n\n(fill in)", text)
        self.assertIn(f"## Most cited papers, {y1 - 4}–{y1}", text)
        self.assertIn("Candidate C1 in `candidates.md`", text)
        self.assertIn(f"--years {y1 - 4}-{y1} --sort cited -n 10", self.out())
        p.write_text("mine, Candidate C1", encoding="utf-8")
        self.lines.clear()
        self.ws.summary("C1")
        self.assertIn("is already C1's summary", self.out())
        self.assertEqual(p.read_text(encoding="utf-8"), "mine, Candidate C1")
        self.assertEqual(self.ws.summary("C5"), 1)

    def test_file_slug(self):
        self.assertEqual(ideas.file_slug("DÏoT: Federated Self-Learning for IoT"), "diot-federated-self-learning-for-iot")
        s = ideas.file_slug("A very long title about lightweight unsupervised intrusion detection on gateways")
        self.assertEqual(s, "a-very-long-title-about-lightweight-unsupervised-intrusion")
        s = ideas.file_slug("Identifying the types of IoT devices in a home network from their traffic")
        self.assertEqual(s, "identifying-the-types-of-iot-devices-in-a-home-network")

    def fill(self, keys=10, words=40, refs=True):
        self.ws.summary("C1")
        p = self.root / "ideas" / "lightweight-intrusion-detection-on-a-home-gateway.md"
        text = p.read_text(encoding="utf-8").replace("(fill in)", " ".join(["word"] * words))
        cat = catalogue.Catalogue(self.root / "sources" / "catalogue.csv")
        for i in range(keys):
            cat.upsert({"key": f"top{i}2024x", "status": "candidate", "title": f"Paper {i}", "year": "2024",
                        "authors": "Doe et al."})
        cat.save()
        items = "\n".join(f"{i + 1}. [@top{i}2024x]: a reason" for i in range(keys))
        text = text.replace("<!-- The 10", items + "\n\n<!-- The 10")
        p.write_text(text, encoding="utf-8")
        if refs:
            self.ws.refs(p, write=True)
        return p

    def test_a_filled_summary_passes(self):
        self.fill()
        rc, out = self.check()
        self.assertIn("RESULT: PASS", out, out)
        self.assertEqual(rc, 0)

    def test_summary_problems(self):
        p = self.fill(keys=4, words=130, refs=False)
        rc, out = self.check()
        name = "ideas/lightweight-intrusion-detection-on-a-home-gateway.md"
        self.assertIn(f"WARN {name}: 650 words in its sections: more than one page", out)
        self.assertIn(f"WARN {name}: lists 4 of the 10 most cited papers asked for", out)
        self.assertIn(f"FAIL {name}: the reference list does not match the citations: run ideas.py refs {name} "
                      "--write", out)                     # the skeleton's section holds only a comment
        self.assertIn("RESULT: FAIL", out)
        p.write_text(p.read_text(encoding="utf-8").split("## References")[0], encoding="utf-8")
        rc, out = self.check()
        self.assertIn(f"FAIL {name}: no '## References' section", out)
        p.write_text(p.read_text(encoding="utf-8").replace("## Gap", "## Gaps"), encoding="utf-8")
        rc, out = self.check()
        self.assertIn("no section '## Gap'", out)

    def test_too_many_summaries(self):
        for i in range(4):
            (self.root / "ideas" / f"s{i}.md").write_text(f"# S{i}\n\nCandidate C1 in candidates.md\n",
                                                           encoding="utf-8")
        rc, out = self.check()
        self.assertIn("4 summaries: the pack asks for 3", out)
        self.assertIn("C1 already has a summary", out)


class Proposal(Base):
    def setUp(self):
        super().setUp()
        self.write_ideas(HEAD.replace("not yet", "C1 (2026-12-06)") + candidate() + "\n" + RANKING)

    def test_skeleton_from_the_pack_and_the_choice(self):
        self.assertEqual(self.ws.proposal(), 0)
        p = self.root / "drafts" / "proposal.md"
        text = p.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Lightweight intrusion detection on a home gateway\n"))
        for s in ("Problem and motivation", "Objectives and research questions", "Related work and the gap",
                  "Method and preliminary design", "Data, baseline and evaluation", "Plan across Parts A and B",
                  "Risks"):
            self.assertIn(f"## {s}\n\n(fill in)", text)
        self.assertIn("## References\n\n<!-- made by ideas.py refs drafts/proposal.md --write", text)
        self.assertIn("names no proposal document", text)
        p.write_text("mine", encoding="utf-8")
        self.ws.proposal()
        self.assertEqual(p.read_text(encoding="utf-8"), "mine")

    def write(self, body_extra=""):
        self.ws.proposal()
        p = self.root / "drafts" / "proposal.md"
        text = p.read_text(encoding="utf-8")
        fills = iter(["Gateways see all traffic [@mirsky2018kitsune].",
                      "- RQ1. How small?\n- RQ2. How fast?" + body_extra,
                      "Kitsune [@mirsky2018kitsune].", "Autoencoders. [AUTHORS: the hardware]",
                      "IoT-23 and Kitsune [@mirsky2018kitsune].", "Part A writes Chapters 1 to 5.",
                      "The data may not fit."])
        while "(fill in)" in text:
            text = text.replace("(fill in)", next(fills), 1)
        p.write_text(text, encoding="utf-8")
        return p

    def test_a_written_proposal_passes_once_its_references_are_made(self):
        p = self.write()
        rc, out = self.check()
        self.assertIn("FAIL drafts/proposal.md: the reference list does not match the citations", out)
        self.assertEqual(self.ws.refs(p, write=True), 0)
        rc, out = self.check()
        self.assertIn("INFO drafts/proposal.md: 1 [AUTHORS: ...] places", out)
        self.assertIn("RESULT: PASS", out, out)
        text = p.read_text(encoding="utf-8")
        self.assertIn("## References\n\n- [@mirsky2018kitsune] Y. Mirsky, T. Doitshman, Y. Elovici, and A. Shabtai, "
                      "“Kitsune:", text)
        self.assertTrue(text.rstrip().endswith("skeleton made by ideas.py proposal."))

    def test_proposal_problems(self):
        p = self.write(body_extra="\n- RQ3. a\n- RQ4. b\n- RQ5. c [@white2021unsupervised] [@ghost2020x]")
        self.ws.refs(p, write=True)
        rc, out = self.check()
        self.assertIn("WARN drafts/proposal.md: 5 research questions", out)
        self.assertIn("[@white2021unsupervised] is not in the bib: include it: lit.py add white2021unsupervised", out)
        self.assertIn("[@ghost2020x] is not in the bib: find it with lit.py search", out)
        text = p.read_text(encoding="utf-8").replace("## Risks\n\nThe data may not fit.", "## Risks\n\n(fill in)")
        p.write_text(text.replace("## Related work and the gap", "## Related work"), encoding="utf-8")
        rc, out = self.check()
        self.assertIn("FAIL drafts/proposal.md: 'Risks' is not written yet", out.replace("'## Risks'", "'Risks'"))
        self.assertIn("WARN drafts/proposal.md: no '## Related work and the gap' section", out)


    def test_paths_are_found_from_a_subfolder(self):
        """In the install test the agent's shell was left in notes/, and `refs drafts/proposal.md`
        found no file: a relative path is also read from the workspace's root."""
        p = self.write()
        (self.root / "notes").mkdir(exist_ok=True)
        here = os.getcwd()
        os.chdir(self.root / "notes")
        try:
            self.assertEqual(self.ws.refs(Path("drafts/proposal.md"), write=True), 0)
        finally:
            os.chdir(here)
        self.assertIn("## References\n\n- [@mirsky2018kitsune]", p.read_text(encoding="utf-8"))


class Refs(Base):
    def test_refs_prints_from_the_bib_and_the_catalogue(self):
        p = self.root / "x.md"
        p.write_text("# X\n\nA [@mirsky2018kitsune] and [@white2021unsupervised], again [@mirsky2018kitsune]"
                     " and [@ghost2020x].\n<!-- [@hidden2020x] -->\n", encoding="utf-8")
        self.assertEqual(self.ws.refs(p), 1)
        lines = self.lines
        self.assertTrue(lines[0].startswith("- [@mirsky2018kitsune] Y. Mirsky"))
        self.assertEqual(lines[1], "- [@white2021unsupervised] White and Legg, “Unsupervised One-Class Learning for "
                                   "Anomaly Detection on Home IoT Network Devices,” A Venue, 2020. "
                                   "doi: 10.1109/cybersa52016.2021.9478248.")
        self.assertIn("[@ghost2020x] (not in the bib or the catalogue", lines[2])
        self.assertEqual(len([ln for ln in lines if ln.startswith("- ")]), 3)

    def test_write_replaces_or_inserts_the_section(self):
        p = self.root / "x.md"
        p.write_text("# X\n\nA [@mirsky2018kitsune].\n\n## Changes\n\n- today\n", encoding="utf-8")
        self.ws.refs(p, write=True)
        text = p.read_text(encoding="utf-8")
        self.assertIn("A [@mirsky2018kitsune].\n\n## References\n\n- [@mirsky2018kitsune] Y. Mirsky", text)
        self.assertLess(text.index("## References"), text.index("## Changes"))
        p.write_text(text.replace("A [@mirsky2018kitsune].", "No citation now."), encoding="utf-8")
        self.ws.refs(p, write=True)
        text = p.read_text(encoding="utf-8")
        self.assertIn("## References\n\n(no citations yet)\n\n## Changes", text)
        self.assertEqual(text.count("## References"), 1)


class Status(Base):
    def test_status_lines(self):
        self.assertEqual(self.ws.status_lines(), [])
        self.write_ideas(HEAD.replace("not yet", "C1 (2026-12-06)") + candidate())
        self.ws.proposal()
        self.assertEqual(self.ws.status_lines(), [
            "ideas: 1 candidate, 0 summaries, chosen C1 (Lightweight intrusion detection on a home gateway)",
            "proposal: drafts/proposal.md, 7 sections not written yet"])


class Demo(unittest.TestCase):
    """The demo thesis's ideas and proposal pass the check, offline."""

    def test_demo_ideas_and_proposal(self):
        if not (DEMO / "ideas" / "candidates.md").exists():
            self.skipTest("the demo has no ideas yet")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "thesis.yaml").write_text("pack: liu-mcce\ntemplate: cce-2025-2026\n", encoding="utf-8")
            for sub in ("ideas", "sources", "drafts", "notes"):
                if (DEMO / sub).exists():
                    shutil.copytree(DEMO / sub, root / sub, ignore=shutil.ignore_patterns("papers"))
            lines = []
            ws = ideas.open_workspace(root, out=lines.append)
            rc = ws.check()
            out = "\n".join(lines)
            self.assertIn("RESULT: PASS", out, out)
            self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()

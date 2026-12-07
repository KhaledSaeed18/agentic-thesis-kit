# Demo thesis: lightweight intrusion detection for home IoT networks

A fictional thesis, used to test the kit and to show what a workspace holds. The thesis, its team and its supervisor are invented. **Its sources are real**: each was checked on 2026-12-06 against its own record (Crossref, DataCite, arXiv or the publisher's page), and every number in the draft comes from a note that says where it is in the source.

The first five sources came with the proposal. The kit's `literature` skill then searched OpenAlex, screened the results, followed the references and added two more (DÏoT and Realguard); the catalogue, the search log, the notes, the gap list and the survey report in this folder are what that run produced.

The kit's `ideate` and `proposal` skills were then run on the same thesis, as if from its start. From the interest "IoT security" (the program course CENG685 Security), `ideate` checked three topic candidates against recent papers and the program's five topic checks, ranked them and wrote a one-page summary of each, with the ten most cited papers of 2022–2026 on its topic. The fictional students chose the first candidate, the topic of this thesis. `proposal` then wrote the proposal from the notes. The searches showed that recent works already run unsupervised detectors on a Raspberry Pi, so the chosen topic's gap is scored `unclear`, not `met`: the kit never rounds a score up.

The kit's `supervisor` and `progress` skills then kept the fictional supervisor's side: a first meeting on the one-page summaries (three rules, one question), the proposal sent by email (two questions asked), and the supervisor's emailed comments (two questions answered, three rules added, one of them replacing an earlier one, a new question, and a table design that sets `thesis.yaml`). The week's progress summary was written from what the workspace logged.

## What is here

| Path | What it holds |
|---|---|
| `sources/references.bib` | seven checked entries: Mirai, N-BaIoT, Kitsune, DÏoT, Realguard, CICIoT2023, IoT-23 |
| `sources/catalogue.csv` | every source considered: 7 included, 37 candidates, 3 excluded, each with its reason (made by `lit.py`). 33 of the candidates are the works the topic candidates name; their reasons start with C1, C2 or C3 |
| `sources/searches.md` | the 14 searches that found them (made by `lit.py search`) |
| `ideas/candidates.md` | three topic candidates, each with its problem, method, data, baseline, gap, feasibility and searches, the program's five checks scored with evidence, a ranking, and the students' choice (made with `ideas.py`) |
| `ideas/<title>.md` | the one-page summary of each candidate for the first supervisor meeting, with its ten most cited papers and a generated reference list |
| `drafts/proposal.md` | the proposal: problem, three research questions, related work and the gap, method, data and evaluation, the plan across Parts A and B, risks, and a generated reference list |
| `sources/SOURCES.md` | where each open copy is, and how each entry was checked |
| `notes/` | one note per source: facts with IDs, and where each is in the source |
| `notes/gaps.md` | the gap list: three gaps, each citing the facts it rests on |
| `notes/survey.md` | the survey report: scope, how the sources were found, what they show, the gaps and the limits |
| `drafts/ch1_introduction.md` | Chapter 1, in the kit's draft format: citations, cross-references, a figure, a table, abbreviations |
| `drafts/figures/home_network_ids.svg` | the chapter's figure, drawn for the thesis |
| `log/meetings/` | three records of fictional exchanges with the supervisor: a meeting, the proposal sent, and his emailed comments (made with `supervisor.py`) |
| `rules/supervisor.md` | six fictional supervisor rules, each with the skills it applies to, how it is checked and the record it came from; S3 was replaced by S6 |
| `log/questions.md` | three questions for the supervisor: two answered (each with the rule it became), one open |
| `log/progress/2026-W49.md` | the week's progress summary, every Done item with its evidence (made with `kit.py progress`) |
| `log/CHANGELOG.md` | the log the supervisor engine wrote while the records were kept |

The PDFs are not in the repository (they stay out of git). The kit's `lit.py fetch` downloads the open copies into `sources/papers/<subject>/`; `sources/SOURCES.md` lists them, and the two a script cannot fetch.

## Try it

On Windows with desktop Word and the kit installed (or loaded with `claude --plugin-dir <kit folder>`):

1. Make an empty folder, open it in Claude Code and run `/thesis:start`: entry point "I only need to write the report", pack `liu-mcce`, Part A, the title "Lightweight Intrusion Detection for Home IoT Networks".
2. Copy `sources/`, `notes/`, `drafts/`, `rules/` and `log/` from here into the new workspace (the copies replace the empty files `start` made). Rule S5 asks for a table design that the new `thesis.yaml` does not set yet: `supervisor.py check` lists it, and `py "<kit folder>/engine/supervisor.py" apply S5` sets it, as a student would after agreeing.
3. Get the papers: ask for them (`/thesis:literature`), or run `py "<kit folder>/engine/lit.py" fetch` in the workspace. It downloads the open copies and extracts their text; it lists the two that need a browser.
4. Check the sources and the chapter: `/thesis:audit`. Every entry matches its record, and every number in Chapter 1 is found in its source.
5. Ask for Chapter 1 to be placed: `/thesis:report place drafts/ch1_introduction.md as Chapter 1`. Or have the kit write its own Chapter 1 from the notes first, with `/thesis:write`.

The placed chapter passes the audit and the link check (`word.py check`).

To try the topic step instead: make a workspace with `/thesis:start` and the entry point "I have nothing yet", then run `/thesis:ideate` with the interest "IoT security", and `/thesis:proposal` once a candidate is chosen. Compare what it makes with `ideas/` and `drafts/proposal.md` here. Searches change as papers are published and cited, so the candidates will differ.

To try the supervisor step: in a workspace, run `/thesis:supervisor` and paste notes from a meeting, or an email. Compare the record, the rules and the questions it makes with `log/` and `rules/` here. Then `/thesis:progress` writes the week's summary.

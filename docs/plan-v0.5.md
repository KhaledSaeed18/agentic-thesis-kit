# Plan for v0.5: Experiments and figures

Status: carried out in v0.5.0, released on 2026-12-07. Written 2026-12-07, after v0.4.0 was released, as the working brief for v0.5. The twelve decisions of section 3 were settled on 2026-12-07 with their recommendations, as D45–D56 in [`decisions.md`](decisions.md), which also fix the formats of the plan, the runs and the figure sidecars.

**Done when** (design section 14): an experiment plan and the students' code go in; recorded runs, result tables and figures come out, and every number in the results chapter traces to a recorded run or a cited source. Shown on the demo thesis, and by an install test from GitHub.

## 1. What v0.5 adds

| Skill | Needs | Makes | Can import instead |
|---|---|---|---|
| `experiments` | the research questions (from `proposal`), the chosen topic's data, baseline and method, and the students' code | an experiment plan in `experiments/plan.md` (each experiment tied to a research question, with its data, split, baseline, method, metrics and seeds, written before the runs); the datasets' register `data/datasets.yaml` (source, licence, version, SHA-256, personal data or not); one read-only folder per run with its command, code commit, data hashes, settings, environment, metrics and log; result tables made from the runs, ready for a draft | runs made elsewhere (a lab computer, a notebook, a cloud GPU), brought in with what is known about them and the rest marked unknown |
| `figures` | recorded runs or data, a design to draw (for Chapter 6), or a figure the students already made | one script per figure in `code/figures/` that writes the picture to `drafts/figures/`, with a sidecar file naming its inputs and their hashes, its kind and its description; a plotting style made from the pack (the template's font, sizes that stay readable at the placed width, a palette that also reads in grayscale); a check that finds missing, stale, blurry or uncited figures | a figure drawn by hand (draw.io, PowerPoint, Visio), kept with its editable source |

Both are Agent Skills (`skills/experiments/SKILL.md`, `skills/figures/SKILL.md`), like the others.

**Why one version.** The figures that matter most in a thesis plot its results, and its result tables are made from the same runs. Building both together lets one check follow a number from the run, through the table or the figure, to the sentence in Chapter 7.

**What the kit will not do.** It never writes a result the students did not get, never runs code the students have not seen, and never chooses the model to report by looking at the test data. These are the experiment counterparts of the kit's rules for sources: everything points to its evidence, and the students decide.

## 2. What already exists

- **Placing figures and tables** (`place_draft.py`): `[FIGURE N-M: file=… | caption=… | width=…]` puts a picture in Figure Style with the template's caption fields; `[TABLE …] … [/TABLE]` copies the template's sample table and fits it to the draft. `figure_width` (D17) sets the default width as a share of the text width. The link check already reports a figure or table that is never cited (T10).
- **The claims check** (`claims.py`) finds every number in a cited sentence or table row and looks for it in the cited papers' text and notes. It knows nothing about runs: a number in a results chapter is either cited to a paper or reported as unchecked.
- **The workspace** has `drafts/figures/` (`paths.figures`) for the pictures and nothing else for figures; there is no `code/`, `data/` or `experiments/` folder, and `thesis.yaml` has no `paths:` entries for them. `place_draft` has no marker it drops: an `[AUTHORS: …]` left in a draft would be placed as text.
- **The pack** says Chapter 7 is "the realisation down to code level, then the evaluation", in Part B, and Chapter 6 is the design, preliminary in Part A. Template rules T8–T11 cover figure and table captions, placing and citing. The template's body text is Times New Roman 12 pt. The pack says nothing about code, data, runs or figure style.
- **Topic candidates** (`ideate`) already name each topic's data, baseline and method, and the proposal's research questions are in `drafts/proposal.md`. The experiment plan starts from them.
- **Project rules** (design section 6) already give "a figure colour palette" as an example of a project rule; no skill reads one yet.
- **The demo** has one figure (`drafts/figures/home_network_ids.svg`, a drawing placed in Chapter 1) and no experiments.
- **This machine** has numpy; matplotlib and scikit-learn are not installed. The engine's requirements (`engine/requirements.txt`) include neither.

## 3. Decisions to settle

Each had a recommendation. All twelve were settled on 2026-12-07 with their recommendations, as D45–D56.

1. **Two skills, one version.** Recommended: `experiments` and `figures` (`/thesis:experiments`, `/thesis:figures`), as named in design section 7, built together as v0.5 "Experiments and figures". `presentation` and `defense` stay later.
2. **Code and data live in the workspace, data stays out of git.** Recommended:
   - the students' code in `code/` (or another repository named in `paths.code`, whose commit is recorded the same way);
   - data in `data/`, ignored by git, with `data/datasets.yaml` listing each dataset: where it comes from, its licence, its version, its files' SHA-256, how to get it again, and whether it holds personal data;
   - the kit never commits data and never downloads a dataset that needs a sign-in or a licence to be accepted: the students do that, and the kit records the hash;
   - personal data is flagged for Chapter 5 (ethics), and nothing is copied out of `data/` into drafts.
3. **The plan comes before the runs.** Recommended: `experiments/plan.md` with one entry per experiment `E<n>`:
   - the research question it answers;
   - the hypothesis;
   - the dataset and split;
   - the baseline or baselines;
   - the method and its settings;
   - the metrics;
   - the seeds;
   - which split decides the choices (validation, never test);
   - what result would answer the question.
   A change after runs have started is a new version of the entry with its reason and date, never a silent edit. The report's method section can then say what changed and why.
4. **One read-only folder per run.** Recommended: `experiments/runs/<date>-<E>-<slug>/` with:
   - `run.yaml`: the experiment, the command, the code commit and whether the code had uncommitted changes, the data hashes, the seed, the settings, the environment (Python and package versions, CPU or GPU), and the start, end and duration;
   - `metrics.json`;
   - the run's log.
   Two ways in:
   - `experiments.py run E1 -- <command>` runs a command on this computer and records it;
   - `experiments.py import` brings in a run made elsewhere, marking what is not known as `unknown`, never guessed.
   Failed and stopped runs are recorded too. A run is never deleted: one that should not count is marked `excluded`, with the reason. Once recorded, the guard hook keeps the folder read-only, as it does the snapshots.
5. **Every result number traces to a run.** Recommended:
   - **Tables:** `experiments.py table` makes a result table from the runs: mean ± standard deviation over the seeds, with the number of runs. It writes it as a `[TABLE]` block for a draft, with each cell's source in a comment.
   - **Numbers in the text:** a result in a sentence carries a marker, `0.94 [RUN: E1/pca f1 mean]`, which `place_draft` drops while keeping the number (its first such marker; it also refuses a draft that still holds an `[AUTHORS: …]` place).
   - **The check:** `experiments.py check` finds every `RUN` marker and table cell and compares the number, at its printed precision, with the runs. `claims` counts a number with a `RUN` marker as checked.
   - **What the check reports:** a missing run, an excluded run, a value that does not match, or a run whose code had uncommitted changes.
6. **Honesty rules for results.** Recommended, written into the skill and checked where a check can:
   - no number for a run that did not happen; a placeholder is `[AUTHORS: result of E2]`;
   - every experiment in the plan is reported, including negative and failed ones;
   - the model or setting to report is chosen on the split the plan names, and `check` warns when a run's settings were picked after a test-set run of the same experiment;
   - results over seeds show their spread;
   - the interpretation is the students' (`[AUTHORS: …]`).
   The agent may help write and debug the students' code. The students read it before it runs, and the commit says the agent helped.
7. **Figures are made by code, with a record of their inputs.** Recommended:
   - each figure has a script `code/figures/<name>.py`, versioned with the students' code;
   - the script writes `drafts/figures/<name>.svg`, plus `<name>.fig.yaml`, which names the script, the inputs (runs or data files) and their hashes, the date, the figure's kind (plot, diagram, photo, screenshot, adapted) and a one-sentence description;
   - `figures.py make NAME` runs a script and writes the sidecar;
   - `figures.py check` reports and never edits. It reports:
     - a figure whose inputs changed since it was made (stale);
     - a placed figure with no sidecar;
     - a raster figure below the pack's minimum resolution at its placed width;
     - a figure file used by no draft;
     - a figure in a draft that is never cited (`xrefs.py` already does this in Word).
8. **Formats and style come from the pack.** Recommended:
   - **Formats:** SVG for plots and diagrams (sharp at any size; Word 365 places SVG, and the demo already uses one), and PNG at 300 dpi or more at the placed width for photos and screenshots.
   - **A `figures:` block in the pack:** the template's font (Times New Roman); the smallest text size in a figure at its placed size (8 pt); the minimum resolution (300 dpi); the formats.
   - **The plotting style:** `figures.py style` writes `code/figures/thesis.mplstyle` from that block and from `figure_width`, so that a plot made at the placed size needs no scaling.
   - **The palette:** a project rule. By default it is colour-blind safe, and lines also differ by marker and dash, so the figures read when printed in grayscale.
9. **Diagrams: by script, or drawn by the students.** Recommended:
   - **By script:** the kit accepts any script the students can run, such as matplotlib or a Graphviz `dot` file (`doctor` offers Graphviz only when asked).
   - **Drawn by the students:** a diagram drawn in draw.io, PowerPoint or Visio is brought in with `figures.py import`. It keeps its editable source next to the exported SVG, and its sidecar says it was drawn, by whom and from what.
   - The kit does not choose one tool for everyone.
10. **Figures from other works, and alternative text.** Recommended:
    - a figure is never cut from a paper's PDF; it is redrawn, its caption ends "Adapted from [n]." with a citation, and its sidecar records the source and any permission;
    - `figures.py check` reports an `adapted` figure whose caption has no citation;
    - `place_draft` sets each placed picture's alternative text from its sidecar's description, so the report is readable with a screen reader.
11. **Two engine modules, light dependencies.** Recommended:
    - `engine/experiments.py` and `engine/figures.py` use only the standard library and PyYAML, like `supervisor.py`;
    - matplotlib (and numpy) are needed only by the students' figure scripts, so they are optional: `doctor` checks them and installs them only after the students agree, and `engine/requirements.txt` lists them in a separate optional group;
    - the unit tests need no network, no Word and no matplotlib (the figure scripts in the tests write SVG text directly).
12. **The demo's experiment runs on synthetic data.** Recommended:
    - a seeded script makes a small synthetic home-network flow dataset (no download, no licence, no personal data), and the demo says so wherever its results appear;
    - E1 compares a threshold baseline with an unsupervised detector, in numpy only, over three seeds;
    - its results feed a Chapter 7 excerpt with a result table, two figures (a plot made from the runs and a Chapter 6 architecture diagram), and `RUN` markers;
    - to build the demo's figures, matplotlib is installed on the development machine.

Out of scope for v0.5:
- running on remote GPUs or clusters (their runs come in through `import`);
- experiment-tracking services (MLflow, Weights & Biases), whose export a later version could import;
- automatic hyperparameter search;
- statistical tests beyond mean, spread and the number of runs (noted as a known limit);
- downloading datasets that need a sign-in;
- running Jupyter notebooks (a notebook's results come in through `import`);
- the `presentation` and `defense` skills;
- the `agents/` subagents (design section 8, still planned).

## 4. Steps

Small commits. Run the unit tests after every engine change, and the leak check (`py -I scripts/leak_check.py`) after every new file. Nothing from a real thesis's code, data or results goes into this repository: every example is the fictional demo's, on synthetic data.

1. **Settle decisions 1–12** above (record D45 onwards; update `design.md` sections 6, 7, 8, 10, 11 and 14).
2. **Pack:** a `figures:` block in `packs/liu-mcce/pack.yaml` (font and sizes from the template, the minimum resolution, the formats; the kit's defaults marked as the kit's) and, if Chapter 7 needs one, a program rule on reporting results, with an ID and a source. Document both in the pack README and design section 11.
3. **Engine:**
   - `engine/experiments.py`: `plan` (an entry's skeleton, never overwrites), `dataset add`, `run`, `import`, `exclude`, `table`, `check`. `check` reports and never edits: the plan's fields, every run's record and its data hashes against `datasets.yaml`, the `RUN` markers and the table cells against the runs, runs with uncommitted code, and test-set choices. Unit tests with no network.
   - `engine/figures.py`: `style`, `make`, `import`, `check`. Unit tests with no network and no matplotlib.
   - `claims.py` counts a `RUN`-marked number as checked by `experiments.py check`; `place_draft.py` drops `RUN` markers, refuses a draft with an `[AUTHORS: …]` place left, and sets alternative text from the sidecar.
   - `kit.py`: `init` makes `code/` (with `code/figures/`), `data/` (with its `.gitignore` entry and `datasets.yaml`) and `experiments/`, with their `paths:` entries; `update` adds them to older workspaces; `progress` lists the week's runs and figures as evidence; `status` reports the plan's experiments without runs, stale figures and unchecked results. Tests for each.
   - `supervisor.py`: `experiments check` and `figures check` become checks a rule can name.
   - The guard hook keeps recorded runs read-only.
4. **Skill `experiments`:** `skills/experiments/SKILL.md`.
   - Read the rules for `experiments`, the proposal's research questions and the chosen candidate.
   - Write the plan with the students, entry by entry, and register the datasets.
   - Help with the code, which the students read before it runs. Run or import each run, and record failures too.
   - Make the result tables, and run `check`.
   - Leave the interpretation to the students.
5. **Skill `figures`:** `skills/figures/SKILL.md`.
   - Read the rules for `figures` and the pack's `figures:` block, then write the style.
   - For each figure, choose its kind with the students, write or import it, make it, and add it to a draft with its caption and citation.
   - Run `check`, then `report` to place the figure and look at its page.
6. **Hook the skills in:**
   - `write`: Chapters 6 and 7 use `RUN` markers and result tables, never typed results.
   - `report`: runs `experiments.py check` and `figures.py check` before placing.
   - `audit`: covers results as well as sources.
   - `supervisor`: a rule about figures or results names its check.
   - `progress`: lists runs and figures as evidence.
   - `start`: the brief lists the new skills and folders.
   - `status`, `README.md`, `engine/README.md`, and design sections 7, 8 and 10.
7. **Demo thesis** (`examples/demo-thesis/`), on synthetic data (decision 12):
   - `data/`: the generator script, and `datasets.yaml` with the generated file's hash;
   - `experiments/`: `plan.md` with E1 (and one more experiment left planned, with no runs, to show how `status` reports it), and three recorded runs;
   - `code/figures/` and `drafts/figures/`: the result plot, and the architecture diagram, both made with a sidecar;
   - a Chapter 7 excerpt with a result table and `RUN` markers;
   - every check passes: `experiments.py check`, `figures.py check` and `claims`. The demo README and the counts the tests expect are updated.
8. **Checks before each push:**
   - `py -m unittest discover -s engine/tests`;
   - `claude plugin validate .` (one known warning: the root `CLAUDE.md`);
   - `py -I scripts/leak_check.py --commits` (the pre-push hook runs it);
   - on the demo: `experiments.py check`, `figures.py check`, `supervisor.py check`, `ideas.py check`, `lit.py verify`, `lit.py check-notes`, and `lit.py claims` on Chapters 1 and 7;
   - the Word self-test, since `place_draft` changes (it takes about an hour).
9. **Install test from GitHub,** after pushing, before the release. Bump the version in `.claude-plugin/plugin.json` first. In a scratch folder outside the repository, headless `claude -p` rounds:
   - **Round 1:** `/thesis:start`, then `/thesis:experiments` with given research questions and a small given script. Expect:
     - a plan with an entry per question;
     - a dataset registered with its hash;
     - runs recorded with their commit and environment, including one deliberately failing run, recorded as failed;
     - a result table;
     - `check` PASS;
     - no result typed by hand.
   - **Round 2:** `/thesis:figures` for a plot of those runs and a hand-drawn diagram given as an SVG. Expect:
     - the style written;
     - the plot made with its sidecar, and the diagram imported with its source;
     - after one run is excluded, `check` reports the plot as stale.
   - **Round 3:** `kit.py update` on a workspace made by 0.4, then `/thesis:status`. Expect: the new folders added and nothing else changed.
   Fix what the rounds expose, with a test for each bug, and run the round again.
10. **Release v0.5.0:**
    - the version in `plugin.json`;
    - `CHANGELOG.md`: `[0.5.0]` with Added, Changed and Fixed, and the install test;
    - the status lines in `README.md` and `AGENTS.md`;
    - a tag and a GitHub release titled "v0.5.0: Experiments and figures", in the format of v0.4.0.

## 5. v0.4 follow-ups folded in

From the v0.4 release; neither blocks v0.5:
- The Word self-test takes about an hour, and its output reaches a redirected log only at the end. It should print each check's time and flush as it goes, so that a slow check can be found and a long run can be followed.
- `kit.py update --brief` exists, but a student learns of it only from `update`'s note or from `status`. `start` and the README's "Install or update" section should name it.

## 6. Rules that still hold

- Nothing personal in this repository: no real thesis, student, supervisor, code, dataset or result. The demo is fictional, and its data is synthetic.
- University specifics live in the pack, never in a skill.
- The students decide: the kit proposes plans, figures, tables and settings, and applies each only after a yes. Their results and the meaning of their results are theirs.
- Every number points to its evidence: a source, or a recorded run. Nothing is invented.
- The report changes only through Word; the template never changes.
- Plain English, short sentences, checkable steps.
- Every change goes in `CHANGELOG.md` under `[Unreleased]`; every settled decision goes in `decisions.md`.

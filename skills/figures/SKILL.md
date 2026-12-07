---
name: figures
description: Make, bring in and check a thesis's figures, in a workspace made by agentic-thesis-kit. Use when students need a plot of their results, a diagram of their design (Chapter 6), a figure redrawn from a paper, a photo or screenshot in the report, or ask why a figure looks wrong ("plot the F1 scores", "add our architecture diagram", "the text in the figure is too small"). Writes each made figure as a script with a record of its inputs, uses a style from the university's template, and checks for stale, blurry, unrecorded, unused or uncredited figures. Never cuts a figure out of a paper.
---

# Figures

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. Run `py "${CLAUDE_PLUGIN_ROOT}/engine/figures.py"` (written `FIG` below), `py "${CLAUDE_PLUGIN_ROOT}/engine/experiments.py"` (written `EXP`) and `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py"` (written `SUP`) with plain `py` (never `py -I`) from inside the workspace. Write each command out in full every time, one command per call.

## Rules that are never broken

1. **A plot is made from recorded data.** A results plot reads the recorded runs in `experiments/runs/` (or a registered dataset), never numbers typed into the script. Its inputs are listed with `--inputs`, so the kit can tell when it is out of date.
2. **Never cut a figure out of a paper.** A figure based on another work is redrawn, its kind is `adapted`, and its caption ends "Adapted from [@key]." with the source in the bib. A figure copied unchanged needs the publisher's permission, which the students get and record (`--permission`).
3. **Every figure has a record.** Each picture in `drafts/figures/` has a sidecar `NAME.fig.yaml`, made by `FIG make` or `FIG import`. Its description is the picture's alternative text in the report: one plain sentence on what the figure shows.
4. **The students draw what is theirs.** A diagram of their design states their decisions; draft it with them, and let them change it.

## Steps

1. **Read first:** the rules for this skill (`SUP rules --for figures`), the pack's `figures:` block (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/pack.yaml`: the font, the smallest text size, the resolution, the formats), the template's figure rules (the pack's `rules.md`: caption below, numbered by chapter, cited in the text), and `FIG list`.
2. **The style, once:** `FIG style` writes `code/figures/thesis.mplstyle`: the template's font, the placed width (from `report.figure_width` in `thesis.yaml` and the template's text width), text no smaller than the pack's minimum, and a palette that is colour-blind safe and also differs by dash and marker, so it reads in grayscale. A project rule may set `report.figure_palette` (a list of colours) in `thesis.yaml`; run `FIG style` again after it changes. Plots need matplotlib: run the `doctor` skill if it is missing (it installs it only after the students agree).
3. **Choose each figure's kind with the students:**
   - `plot`: from runs or data, made by a script;
   - `diagram`: a design or a process, made by a script (matplotlib, a Graphviz file if the students have Graphviz) or drawn by the students in draw.io, PowerPoint or Visio;
   - `photo` or `screenshot`: taken by the students;
   - `adapted`: redrawn from another work, credited.
4. **A made figure:** `FIG make NAME` writes a skeleton `code/figures/NAME.py` the first time. Write the drawing in it with the students: it uses the style (`plt.style.use(os.environ["THESIS_FIGURE_STYLE"])`), keeps the style's figure size, reads its data from the recorded runs (each run's `metrics.json` and `run.yaml`; skip runs with an `excluded.yaml` and runs whose `status` is not `ok`), and saves to `os.environ["THESIS_FIGURE_OUT"]`. Label the axes with units, and show the spread over seeds (error bars) when the runs have several seeds. Then: `FIG make NAME --inputs "experiments/runs/*-e1-*" --kind plot --description "One sentence on what it shows."` It runs the script and writes the sidecar with the script's and every input's SHA-256. Later, `FIG make NAME` alone makes it again with the same inputs.
5. **A drawn figure, photo or screenshot:** export it (SVG for diagrams, PNG at a high resolution for photos and screenshots), then `FIG import FILE --name NAME --kind diagram --description "..." --source EDITABLE.drawio --drawn-by "Student One"`. The editable source is kept in `code/figures/drawn/`. To change the diagram, edit the source, export it again and import it again with the same name and `--replace`.
6. **An adapted figure:** check that its source is in the bib (the `literature` skill adds it), redraw it (as a made or a drawn figure), and give `--kind adapted --adapted-from KEY`. Its caption ends "Adapted from [@KEY]."
7. **Put it in the draft:** `[FIGURE 7-1: file=drafts/figures/NAME.svg | caption=What the figure shows. | width=0.8]`, and cite it in the text before it, with `[XREF: Figure 7-1]`, and say what the reader should see in it. `width=` is optional; the style assumes `report.figure_width`, so give another width only for a small diagram, and run `FIG check` after.
8. **Check:** `FIG check`. It reports a figure whose script or inputs changed since it was made (make it again), a picture with no sidecar or no description, a photo below the pack's resolution at its placed width, text smaller than the pack's minimum at the placed size, an adapted figure whose caption cites nothing, and pictures no draft uses. Fix every `!!` line. After a run is added or excluded, run `FIG check` again: the plots made from those runs are stale until they are made again.
9. **Place and look:** the `report` skill places the draft. Its picture gets the description as alternative text. Export the page as a PNG (`word.py pdf ... --png`) and look at the figure at its real size with the students.

## What this cannot judge

The check measures size, resolution and records. It cannot tell whether a plot is honest: an axis that does not start at zero, a cherry-picked range, or a colour scale that exaggerates. Look at each figure with the students and ask what a reader would conclude from it.

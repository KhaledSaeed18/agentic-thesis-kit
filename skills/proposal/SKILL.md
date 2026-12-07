---
name: proposal
description: Write a thesis proposal from a chosen topic, in a workspace made by agentic-thesis-kit. Use when the students have chosen a topic (with the ideate skill, or their own idea) and need a proposal for their supervisor, want research questions for it, or bring in a proposal they already wrote to have its sources and claims checked. Includes the topic's first sources (checked, in the bib, with notes), agrees two to four research questions, and writes drafts/proposal.md in the program's sections, checked like a chapter. Ends ready for the literature skill.
---

# Proposal

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. This skill uses two engines. Run them with plain `py` (never `py -I`) from inside the workspace (the folder with `thesis.yaml`):
- `py "${CLAUDE_PLUGIN_ROOT}/engine/ideas.py"` (written `IDEAS` below): the chosen topic, the proposal's skeleton, its reference list and its check.
- `py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py"` (written `LIT` below): sources, notes and the checks of sources and numbers.

Write each command out in full every time, one command per call: do not put it in a shell variable or chain several commands. Each command's result decides the next step.

## Rules that are never broken

1. **No invented citations, numbers or quotations.** Every citation is a key in `sources/references.bib`, written there by `LIT add` from the source's registered record. Every number in the proposal comes from a note in `notes/`, or is the students' own.
2. **Never call the topic novel**, the first, or unstudied. State the gap with its scope and its sources.
3. **The students decide** the research questions, the scope and the plan. Mark with `[AUTHORS: ...]` what only they can fill in: their choices, their hardware, their dates.
4. **The proposal is never placed in the Word report.** Its parts later seed Chapters 1, 2, 4 and 6.
5. **No personal data leaves the machine.**

## 0. Read first

1. `thesis.yaml`, and the rules for the proposal: `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py" rules --for proposal`. A proposal format, length or deadline the supervisor gave wins over the pack's sections.
2. The pack's `pack.yaml` (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/pack.yaml`): `proposal:` (its sections and its note), `parts:` (what each part delivers), `chapters:` and `topic.requirement`.
3. `drafts/README.md` (the draft format) and `notes/README.md` (the note format).
4. The chosen topic: run `IDEAS check` (it prints the choice), then read that candidate's section in `ideas/candidates.md` and its summary in `ideas/`.
5. What sources exist: `LIT list`.

## 1. Make sure a topic is chosen

- **A candidate is chosen** in `ideas/candidates.md`: go on to step 2.
- **Candidates, but none chosen:** show the ranking and ask the students which one. Record it with `IDEAS choose C2` only after they name it. If they want to ask the supervisor first, stop here.
- **No candidates, but the students have their own idea** (the entry "I have an idea"): write it as a candidate with `IDEAS new "TITLE" --interest "DOMAIN OR INTEREST"`, and check it as the `ideate` skill does in its steps 3 and 4 (searches, data, baseline, gap, the pack's checks). Show the students what the checks found. After they confirm the topic, `IDEAS choose C1`.
- **No idea at all:** run the `ideate` skill first.
- **A proposal the students already wrote:** go to section 7.

## 2. Include the first sources

Take the works the chosen candidate cites (its data, baseline and gap) and any of its most cited papers the proposal will discuss.

1. Include each: `LIT add KEY --subject SUBJECT --why "REASON"`. It writes the bib entry from the record and marks the source included. Subjects are three to six short folder names, such as `detection`, `datasets` or `background`; the `literature` skill keeps using them.
2. `LIT fetch`. It downloads the legal open copies and extracts their text. Give the students the list of papers to download by hand, each with the path to save it to. Once they have, run `LIT text`.
3. **A note per included source:** `LIT note KEY1 KEY2 ...` (one command for all of them), then one fact per row with the source's exact numbers and where each is. To find a fact's page, run `LIT read KEY --find "EXACT WORDS"`. A dataset's note quotes its record. Write only the facts the proposal needs; the `literature` skill adds more later.
4. **The first gap:** write the candidate's gap in `notes/gaps.md` as a `##` section, in the format of `notes/README.md`: the gap with its scope, citing the facts it rests on as `key:ID`, and one sentence on why it matters.
5. `LIT check-notes`. Fix every FAIL and WARN. A number "not in the source's text" means the fact must be read again in the source.

## 3. Agree the research questions

Draft two to four research questions from the gap and the method. Each is one sentence that the thesis's own work can answer (a measurement, a comparison, a system built and tested). Label them RQ1, RQ2, and so on. Show them with the objective, in one sentence, and wait for the students' go. Change what they ask.

## 4. Write the proposal

1. `IDEAS proposal`. It makes `drafts/proposal.md` with the pack's sections and the chosen title, and never overwrites. If the supervisor gave a format, rename and reorder the sections to match it.
2. Write each section from the notes, citing `[@key]`. Replace every `(fill in)`.
   - **Problem and motivation:** why the problem matters, with sourced facts.
   - **Objectives and research questions:** the objective in one sentence, then RQ1 to RQn as a list.
   - **Related work and the gap:** what the included sources did and measured, then the gap with its scope.
   - **Method and preliminary design:** the approach, step by step; `[AUTHORS: ...]` for the choices only the students can make.
   - **Data, baseline and evaluation:** the datasets, the baseline, and the measures that answer each research question.
   - **Plan across Parts A and B** (or the pack's plan section): what each part delivers, from the pack's `parts:`, in plain words. Dates only if the students give them.
   - **Risks:** what could fail, and the fallback for each.
3. Edit for reading, as the `write` skill's step 3 says: plain words, exact terms and numbers, no claimed importance, no filler.
4. `IDEAS refs drafts/proposal.md --write`. It writes the reference list from the bib. Never type it.

## 5. Check

1. `LIT verify`: every bib entry against its record, and every key the drafts cite is in the bib. Fix every FAIL.
2. `LIT claims drafts/proposal.md`: every number in a cited sentence is found in its cited source's text or note, with its page. Resolve every number it does not find. A number without a citation must be the students' own, or it needs a citation.
3. **The overlap check**, as the `write` skill's step 4 says:
   ```
   py "${CLAUDE_PLUGIN_ROOT}/skills/write/scripts/pdftext.py" .cache/papers_text sources/papers
   py "${CLAUDE_PLUGIN_ROOT}/skills/write/scripts/overlap_check.py" drafts/proposal.md --sources .cache/papers_text
   ```
   Deal with every run of shared words.
4. `IDEAS check`: it must end with PASS. INFO lines are information.

## 6. Hand over

1. Add a dated line to the proposal's `## Changes` and to `log/CHANGELOG.md`.
2. Offer to set `stage: literature` and `title: "THE PROPOSAL'S TITLE"` in `thesis.yaml`. Change them only after a yes, with a dated line in `log/CHANGELOG.md`.
3. The next step is the `literature` skill (`/thesis:literature`). Its scope takes the research questions from `drafts/proposal.md`.
4. Tell the students, briefly: the research questions; the sources included, and those to download by hand; anything unverified; the `[AUTHORS: ...]` places they must fill in; and that the proposal is Markdown (this version has no Word or PDF export: they can paste it into a document for the supervisor).

## 7. Bring in a proposal the students already wrote

1. **Get its text.** Markdown: as it is. PDF: `py "${CLAUDE_PLUGIN_ROOT}/skills/write/scripts/pdftext.py" .cache/import THE_FILE.pdf`. Word: `py "${CLAUDE_PLUGIN_ROOT}/engine/word.py" --hidden text .cache/import/proposal.txt THE_FILE.docx` (Word reads it, read-only).
2. **Its references.** A BibTeX file: `LIT import-bib FILE`, then file each source with `LIT add KEY --subject SUBJECT`. Otherwise, for each reference, find its DOI with `LIT search "TITLE"` and include it with `LIT add ID --subject SUBJECT --why "from the students' proposal"`. A reference that cannot be found is reported to the students at once; it is never kept unchecked.
3. **Write it as `drafts/proposal.md`** in the draft format, keeping the students' words, with `[@key]` citations. Ask before moving their text into the pack's sections.
4. Then take steps 2 (notes and the gap), 4.4 (the reference list) and 5 (the checks), and tell the students what does not hold: a reference that does not exist, a number not in its source, wording shared with a paper.

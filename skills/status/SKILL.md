---
name: status
description: Say where a thesis workspace stands and what to do next. Use when a student asks "where am I", "what's next", "what's left for Part A", or opens their thesis folder after a break. Reads thesis.yaml, the pack's deliverables, the drafts, the logs, the supervisor's rules and the report's last check, and checks that the template is unchanged. Changes nothing unless the student agrees.
---

# Where the thesis stands

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. Run its scripts with `py` on Windows, never `py -I`.

## 1. Gather the facts

Run `py "${CLAUDE_PLUGIN_ROOT}/engine/kit.py" status`. It prints the pack, template, part and stage; whether the template and its workspace copy are unchanged; the number of bib entries and PDFs; the catalogue's counts (included, candidates, excluded), the notes and whether there is a gap list; the drafts; the report's last save; the snapshots; and the result of the last report check.

If it says a template **CHANGED**: stop. Tell the student the template must never change and that it has to be restored (from the pack, or from git) before any other work. Nothing else matters until then.

Then read, in this order, and only what exists:
1. `thesis.yaml`: the part, the stage, the entry point.
2. The pack's `pack.yaml`: the current part's `deliverables`, and `chapters` (which chapter belongs to which part). The pack is named in `thesis.yaml`; its folder is `${CLAUDE_PLUGIN_ROOT}/packs/<pack>/`, or `packs/<pack>/` in the workspace if the students keep their own copy.
3. `rules/supervisor.md`: the newest rules, and any marked as open questions.
4. The last ten entries of `log/CHANGELOG.md`, and the newest file in `log/meetings/`.
5. Each draft in `drafts/`: its `## Changes` list (the last entry says how far it got) and its `## Notes`.

## 2. Tell the student

In a short message, plain language:
- **Where they are:** the part and stage, what is done (drafts written, chapters placed, sources collected), and the last check's result.
- **What is next:** the one or two next steps, from the part's deliverables and the stage. Name the skill that does each (`literature` to find and note sources, `audit` to check them, `write` for a chapter, `report` to place and check it). For what each included source still lacks (a PDF, its text, a note), run `py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" list`.
- **What needs them:** open questions for the supervisor, unverified sources or numbers flagged in the drafts, a lock file showing the report may be open in Word.

Do not invent progress. If something cannot be told from the files, say so.

## 3. Update the stage, only if the student agrees

If the work has moved on (for example, every Part A chapter is drafted), suggest the new `stage:` value (ideate, proposal, literature, write, report). Change `thesis.yaml` only after the student says yes, and add a line to `log/CHANGELOG.md` with the date.

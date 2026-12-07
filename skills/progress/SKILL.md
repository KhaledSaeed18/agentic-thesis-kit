---
name: progress
description: Write the week's progress summary from what the workspace logged, in a workspace made by agentic-thesis-kit. Use when students ask "what did we do this week", need a weekly progress report for their supervisor or their grade, or want an agenda for the next meeting. Every item points to its evidence (a log line, a commit, a file); nothing is estimated or invented.
---

# Weekly progress

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. Run `py "${CLAUDE_PLUGIN_ROOT}/engine/kit.py"` (written `KIT` below) and `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py"` (written `SUP`) with plain `py` (never `py -I`) from inside the workspace. Write each command out in full every time, one command per call.

## Rules that are never broken

1. **Only what left a trace.** Every item under the first section (Done) ends with its evidence: a file in backticks, a commit, or the date of its log line. If the students did something the workspace does not show, ask them for the evidence (a file, a commit) or leave it out; do not write it on their word alone without saying so.
2. **No hours, no effort, no judgement.** Never estimate time spent. In a pair, commits are listed by author only as facts, never as who did more.
3. **The students send it.** The summary is a file in `log/progress/`; if it goes to the supervisor, the students send it (D43).

## Steps

1. **Read first:** `thesis.yaml` (the part and the stage), the pack's `progress:` block (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/pack.yaml`: the period, the sections, how progress is graded and its note), and any supervisor rule about progress reports: `SUP rules --for progress`. A format the supervisor gave wins over the pack's sections.
2. **Which week:** this week by default; the students may name another (`2026-W49`). A summary is written once per week.
3. **Gather the facts:** `KIT progress --week YYYY-Www --write`. It prints the week's facts, each with where it comes from (the workspace log, git commits with their authors, the drafts' change lists, searches, snapshots, records, rules, questions and actions), and makes `log/progress/YYYY-Www.md` with the pack's sections and the facts in a comment. It never overwrites: if the file exists, read it and update it with the students' agreement.
4. **Write each section from the facts:**
   - **Done:** what was finished or moved forward, grouped by deliverable (a chapter, the sources, the experiments, the figures, the report), each item with its evidence. Runs, datasets, figures and plan entries come from their log lines; give the run's folder (`experiments/runs/...`) or the figure's file as the evidence, and say how many runs failed, not only the ones that worked. Merge facts that are the same work (a log line and its commit).
   - **Meetings and rules:** each exchange with the supervisor that week (its record), and the rules added, replaced or withdrawn.
   - **Open questions and actions:** from the facts; mark the actions that are late (their date has passed). Experiments planned with no counted run are listed here too.
   - **Next:** one to five steps, from the part's deliverables in the pack, the stage and the open actions. Name the skill that does each, as `status` does.
   - **Blocked:** what waits on someone else (an answer from the supervisor, data, hardware), or "Nothing".
   Remove `(fill in)` from every section; keep the facts comment at the top as the record of what the summary was built from.
5. **Check:** `SUP check`. It checks that each summary has the pack's sections, none left unwritten, and an evidence pointer on every Done item. Fix what it lists.
6. **Show the students** the summary and ask them to correct anything. If they want it as the next meeting's agenda, the `supervisor` skill's section 2 takes it from here. Add a dated line to `log/CHANGELOG.md`: "Progress summary for YYYY-Www".

## What this cannot judge

The summary shows what the workspace recorded. Work kept outside it (paper notebooks, another computer, a shared document) does not appear unless the students bring it in. Say so when the week looks empty.

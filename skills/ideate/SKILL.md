---
name: ideate
description: Find and check thesis topic candidates, in a workspace made by agentic-thesis-kit. Use when students have no topic yet, want topic ideas from a program course or an interest, want their own ideas checked, or prepare their first supervisor meeting. Drafts three to five candidates, checks each against recent papers (through the literature engine) and the program's topic checks, ranks them, writes one-page summaries of the shortlist, and records the students' choice. Never calls a topic novel and never chooses for the students.
---

# Ideate: topic candidates

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. This skill uses two engines. Run them with plain `py` (never `py -I`) from inside the workspace (the folder with `thesis.yaml`):
- `py "${CLAUDE_PLUGIN_ROOT}/engine/ideas.py"` (written `IDEAS` below): the candidates' file, the summaries, the choice and the check.
- `py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py"` (written `LIT` below): searches and sources.

Write each command out in full every time, one command per call: do not put it in a shell variable or chain several commands. Each command's result decides the next step.

## Rules that are never broken

1. **No invented papers, datasets, identifiers or numbers.** A paper or dataset is named only after `LIT add` has found its registered record; it is then cited by the key `LIT add` printed, as `[@key]`. Every fact about a work comes from a search result, its abstract or its record, never from memory. Your own rough ideas are ideas, not facts.
2. **Never call a topic novel**, the first, or unstudied. Say which searches found no work doing the same thing, and their limits: one index (OpenAlex), the words used, the years.
3. **The students choose.** Rank the candidates and say why; never record a choice the students did not make.
4. **Only the engines write** `sources/catalogue.csv`, `sources/searches.md` and the choice line. Edit `ideas/candidates.md` and the summaries by hand only in the places this skill says.
5. **No personal data leaves the machine.** Never send a student's name or email anywhere, and never get an API key for them.

## 0. Read first

1. `thesis.yaml` (the pack, the part, the stage), then the rules about the topic: `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py" rules --for ideate`. They win over anything below.
2. The pack's `pack.yaml` (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/pack.yaml`): `topic:` (the requirement, the checks, the domains, `shortlist`, `summary`, `most_cited`), `first_meeting:` and `literature:`.
3. What exists already: `ideas/README.md` (the format), `ideas/candidates.md` and `sources/searches.md` if they exist. If there are candidates, run `IDEAS check` to see where they stand, and go on from there rather than starting again.

## 1. Agree the starting point

Ask the students, in one message (skip what their request already says):
- **The domain or interest.** Show the pack's domains (course code, title, examples), or take their interest in their own words.
- **Their own ideas**, if they have any. These become candidates too and go through the same checks.
- **Their limits:** hardware they have or can get, skills, and data they cannot use.

## 2. Draft rough ideas, then cut them

1. Draft five to eight rough ideas from the domain or interest, within the pack's requirement (for LIU MCCE: AI at the core). One line each: the problem, the method, the kind of data, the expected result, and three to five search words. Name no paper or dataset yet.
2. Show them. With the students, cut them to three to five. If the students leave it to you, cut by the pack's checks and say why each one went. Keep the students' own ideas unless they drop them.

## 3. Check each candidate

For each kept idea, in turn:

1. **Make its section:** `IDEAS new "TITLE" --interest "DOMAIN OR INTEREST"` (give `--interest` for the first one only). It adds a `## C1. Title` section to `ideas/candidates.md`, with every field and one row per pack check.
2. **Search,** two or three times, with the pack's recent years. `Y0-Y1` is the last `most_cited.years` years (five for LIU), ending this year:
   ```
   py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" search "WORDS" --years Y0-Y1 --sort cited -n 10
   py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" search "WORDS" --years Y0-Y1 --sort recent -n 10
   ```
   Sorted searches look for the words in titles and abstracts. If the results are off the topic because the words have other senses, run the search again with `--in titles`. Add a third search with other words if these miss the core of the idea. To read abstracts, add `--abstracts` with `-n 5`. Each search costs $0.001 of OpenAlex's free daily budget (about 100 searches a day without a key); the output says what is left. Plan about three searches per candidate.
3. **Find the evidence** in the results, or with a search aimed at it:
   - **data:** a public dataset, a simulator or hardware the students can get;
   - **baseline:** a published method the result would be compared with;
   - **gap:** what the recent works leave open.

   Add each work you will name: `LIT add ID --candidate --why "C1: baseline, ..."`. The ID is the DOI, `arXiv:NNNN.NNNNN` or the OpenAlex `W...` the search shows. Start the reason with the candidate's ID. If it prints "not found", say so; never guess another identifier.
4. **Fill in the fields** of the candidate's section (the format is in `ideas/README.md`):
   - **Problem:** one or two sentences: what goes wrong, and for whom.
   - **Method:** the method, and why it fits the problem.
   - **Data**, **Baseline:** each work cited as `[@key]`, with one line on what it gives.
   - **Gap:** with its scope ("among the ten most cited works of 2022–2026 that the search found, none measured X on Y"), citing the works it rests on as `[@key]`. If a recent work already does what the candidate proposes, cite it, narrow the gap to what is left, and say what rests on abstracts only.
   - **Feasibility:** hardware, data size, skills and time, against what the program gives (the pack's facts; two students and about seven months for LIU MCCE).
   - **Novelty searches:** each search's words in backticks, exactly as `LIT search` ran them, then what it found and its limits.
5. **Score each check** in the table: `met`, `unclear` or `not met`, with the evidence: a `[@key]`, a search, or the reasoning. Write `unclear` when the evidence does not settle it; never round it up. A candidate with a `not met` stays on the list, flagged.

## 4. Rank and check

1. Add a `## Ranking` section at the end of `ideas/candidates.md`: every candidate, best first, each with one line on why (the checks, the strength of the gap, the risks).
2. Run `IDEAS check`. Fix every FAIL and WARN; INFO lines are information. A WARN that should stay (for example, a check that is not met) is explained to the students.

## 5. One-page summaries for the shortlist

Take the best-ranked candidates, as many as the pack's `topic.shortlist` (three for LIU MCCE), or the ones the students pick. For each:

1. `IDEAS summary C1`. It makes `ideas/<title>.md` with the pack's sections and a "Most cited papers" heading, and prints the search to run.
2. Fill in each section from the candidate, in plain words, about one page in all. Cite as `[@key]`.
3. **The most cited papers:** take the candidate's most-cited search from step 3 (or run the one `IDEAS summary` printed). Keep only the works on the topic: a famous review of a wider field is not one. If fewer than the pack's `most_cited.count` are left, add those of a second most-cited search with other words (or `--in titles`). Add them in one command: `LIT add ID1 ID2 ... --candidate --why "C1: one of the most cited, Y0-Y1"`. List them under the heading, most cited first, one line each: `1. [@key]: what it gives this topic (N citations).` Above the list, name the searches and say which lines come from the title only and which from the abstract. If fewer works are on the topic, list those and say so in the section.
4. `IDEAS refs ideas/<title>.md --write`. It writes the reference list from the records. Never type it.
5. Run `IDEAS check` again until every file passes.

## 6. The students choose

Show the students the ranking with its reasons, the flags (`not met`, `unclear`) and the paths of the summaries. Ask which candidate they choose. They may want to take the summaries to the supervisor first: then stop here, and say that `/thesis:ideate` or `/thesis:proposal` records the choice later.

Only after the students name a candidate:
1. `IDEAS choose C2`. It writes the choice and the date at the top of `ideas/candidates.md`, and a dated line in `log/CHANGELOG.md`.
2. Offer to set `stage: proposal` in `thesis.yaml`. Change it only after a yes, and add a dated line to `log/CHANGELOG.md`. The next step is `/thesis:proposal`.

## 7. Tell the students

Briefly:
- the candidates and the ranking, with the flags;
- the searches run (how many, and the budget left), and what they cannot show: one index, the words used, and works that were listed but not read in full;
- the summaries ready for the first meeting, and their paths;
- what they must decide.

## Bring in the students' own ideas

An idea the students bring is checked like any other: `IDEAS new` with their title, then steps 3 to 5. Keep their words in the Problem and Method fields, and tell them plainly what the checks found, including a `not met`.

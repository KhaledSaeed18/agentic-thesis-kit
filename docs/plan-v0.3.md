# Plan for v0.3: Ideas and proposal

Status: plan, written 2026-12-06, after v0.2.0 was released. It is the working brief for v0.3. When a point here is settled, it moves to [`decisions.md`](decisions.md) with its date and reason, and this plan is updated to match. The six decisions of section 3 were settled on 2026-12-06 as D29–D34.

**Done when** (design section 14): a course or an interest goes in; checked topic candidates and a proposal draft come out. Shown on the demo thesis, and by an install test from GitHub.

## 1. What v0.3 adds

| Skill | Needs | Makes | Can import instead |
|---|---|---|---|
| `ideate` | a program course or domain from the pack (`topic:` in `pack.yaml`), or the students' interests | 3–5 topic candidates, each checked against the pack's topic checks and against recent papers; a one-page summary of each shortlisted candidate, for the first supervisor meeting | the students' own ideas, checked the same way |
| `proposal` | a chosen topic (from `ideate`, or the students' own idea) | a proposal draft, its first sources (in the bib, with notes) and its research questions, ready for `literature` | an existing proposal, whose sources and claims are then checked |

Both are Agent Skills (`skills/ideate/SKILL.md`, `skills/proposal/SKILL.md`), like the others. Both use the literature engine (`engine/lit.py`) for every paper they name, so v0.3 keeps the rule of v0.2: no citation without a checked record.

## 2. What the pack already gives

`packs/liu-mcce/pack.yaml` already has what `ideate` needs, from the public MCCE thesis guide:
- `topic.requirement`: AI at the core (rule P5).
- `topic.checks`: AI at the core; data, a simulator or hardware is available; a clear baseline; a gap named in recent papers; doable by two students in about seven months.
- `topic.domains`: nine program courses, each with examples.
- `first_meeting`: choose a domain; generate ideas; for three candidates, list the ten most cited papers of the last five years; write one page per candidate (problem, gap, ML method, data, preliminary approach).
- `literature.filter`: the last five years, journal and conference papers, sorted by citations.

What is missing: a proposal format. The public guide names no proposal document; Part A's first deliverable is "the topic agreed with the supervisor" (P3). So the pack gets a `proposal:` block (step 3 below) that says so, and gives the kit's default sections. A supervisor's own format, written in the workspace's `rules/supervisor.md`, wins over it.

## 3. Decisions to settle

Each had a recommendation. All six were settled on 2026-12-06 with their recommendations, as D29–D34 in `decisions.md`, with these details:
- D29: the candidate's field is "Method", not "AI method", because the kit is generic; the pack's checks say whether it must be AI. The one-pagers' sections, their number and their paper list come from the pack (`topic.summary`, `topic.shortlist`, `topic.most_cited`).
- D32: the proposal's research questions are labelled RQ1 to RQ4, and its reference list is generated from the bib (`ideas.py refs --write`).
- D33: the checker is a new module, `engine/ideas.py`, which also writes the skeletons (`new`, `summary`, `proposal`) and records the choice (`choose`).

1. **Where ideas live.** Recommended: `ideas/candidates.md` holds every candidate as one section with fixed fields (problem, AI method, data, baseline, gap with its sources, feasibility, the pack's checks, the novelty searches). `ideas/<slug>.md` holds the one-page summary of each shortlisted candidate (at most three, as `first_meeting` asks). The students' choice is written at the top of `candidates.md` with its date, and in `log/CHANGELOG.md`.
2. **The novelty check runs through the literature engine.** Recommended: for each candidate, two or three `lit.py search` runs (the most cited of the last five years, and the most recent), so every search is logged in `sources/searches.md`. The papers a candidate's gap rests on are added with `lit.py add ID --candidate --why "..."`, so they are resolved against their records and sit in the catalogue; they get no bib entry until the topic is chosen. The kit never says a topic is "novel": it says which searches found no paper doing the same thing, and the limits of those searches (one index, the words used).
3. **The pack's topic checks are scored, not hidden.** Recommended: each candidate gets met, unclear or not met for each check in `topic.checks`, with the evidence (a dataset's DOI, a baseline paper, the gap's facts). A candidate with a "not met" is still shown, but flagged. The kit ranks the candidates and says why; the students choose (principle 6).
4. **Where the proposal lives, and its format.** Recommended: `drafts/proposal.md`, in the kit's draft format, so `lit.py verify` (which reads `drafts/*.md`), `lit.py claims` and the write skill's overlap check cover it with no new code. It is never placed in the report; its parts later seed Chapters 1, 2, 4 and 6. Its sections come from the pack's `proposal:` block; the default is: title; problem and motivation; objectives and research questions; related work and the gap; method and preliminary design; data, baseline and evaluation; plan across Parts A and B (from `parts:`); risks; references.
5. **A checker for ideas.** Recommended: a small engine command that checks `ideas/candidates.md`: every candidate has every field, each pack check has a value and evidence, and every paper it names (DOI, arXiv ID, OpenAlex ID or key) is in the catalogue. Either a new `engine/ideas.py check` or `lit.py check-ideas`; choose whichever keeps `lit.py` simpler. It reports and never edits, like the audit (D27).
6. **The stage moves only with the students' agreement.** `start` sets `stage: ideate` for the entry "nothing" and `stage: proposal` for "idea" (already so in `kit.py`). `ideate` ends by offering `stage: proposal`, and `proposal` by offering `stage: literature` and the `title:` in `thesis.yaml`; each change only after the students say yes, with a line in `log/CHANGELOG.md`.

Out of scope for v0.3: a Word or PDF export of the proposal (Markdown only; note it as a known limit), the supervisor and meeting module (v0.4), and other packs.

## 4. Steps

Small commits. Run the unit tests after every engine change, and the leak check (`py -I scripts/leak_check.py`) after every new or ported file.

1. **Settle decisions 1–6** above (record D29 onwards; update `design.md` sections 7, 10 and 14).
2. **Pack:** add the `proposal:` block to `packs/liu-mcce/pack.yaml`, with its source and the note that no official format exists. If a new program rule is needed, add it to `rules.md` with an ID and a source. Document the block in the pack README and in design section 11.
3. **Engine:** the ideas checker (decision 5), with unit tests in `engine/tests/` that need no network (reuse `litfake.py` and the fixtures). If `kit.py` must change (for example, the generated brief's list of skills, or a template for `ideas/candidates.md`), change it with tests.
4. **Skill `ideate`:** `skills/ideate/SKILL.md`. Steps: read the rules and the pack's `topic:`; agree the domain or interest; draft 5–8 rough ideas and cut them to 3–5; for each, find the data, the baseline and the gap with `lit.py search` and `lit.py add --candidate`; score the pack's checks; write `ideas/candidates.md`; run the checker; write the one-pagers for the shortlist; ask the students to choose; offer the stage change. Import path: the students' own ideas go through the same checks.
5. **Skill `proposal`:** `skills/proposal/SKILL.md`. Steps: read the rules, the pack's `proposal:` block, `rules/supervisor.md` and the chosen candidate; include the gap's sources (`lit.py add KEY --subject S`), fetch them and write their notes (D28); agree two to four research questions; write `drafts/proposal.md` from the notes; run `lit.py verify`, `lit.py claims drafts/proposal.md` and the overlap check; hand the research questions to `literature` (its step 1 already reads `ideas/` and the drafts). Import path: an existing proposal (Markdown, PDF, or a Word file read through Word) has its references brought in with `lit.py import-bib` or `lit.py add`, then the same checks.
6. **Hook the skills in:**
   - `start`: the next steps for the entries "nothing" (`/thesis:ideate`) and "idea" (`/thesis:proposal`), replacing "comes in 0.3".
   - `status`: what is next at the stages `ideate` and `proposal` (read `ideas/` and `drafts/proposal.md`).
   - `kit.py`: the generated brief's list of skills; the `ideas/` row of the folders table.
   - `README.md`, `engine/README.md` (if an engine command is added), design sections 7, 8 and 10.
7. **Demo thesis** (`examples/demo-thesis/`), fictional team, real sources:
   - `ideas/candidates.md`: three candidates in the Security domain (CENG685) from the interest "IoT security". One of them is the demo's topic, lightweight intrusion detection for home IoT networks. Every paper named is real, resolved by `lit.py`, and in the catalogue; every search is in `sources/searches.md`.
   - `ideas/<slug>.md`: the one-pagers.
   - `drafts/proposal.md`: the demo's proposal, citing only checked sources, with numbers from the notes.
   - Update the demo README, `SOURCES.md` and the counts the unit tests expect (catalogue rows, facts, `verify` results).
8. **Checks before each push:** `py -m unittest discover -s engine/tests`; `claude plugin validate .` (one known warning: the root `CLAUDE.md`); `py -I scripts/leak_check.py --commits` (the pre-push hook runs it); on the demo, `lit.py verify`, `lit.py check-notes`, `lit.py claims` on Chapter 1 and the proposal, and the ideas checker. The Word self-test (`engine/selftest.py`) if anything near the report changed.
9. **Install test from GitHub,** after pushing, before the release. Bump the version in `.claude-plugin/plugin.json` first, or reinstall at the same version (`claude plugin uninstall thesis@agentic-thesis-kit --scope user`, then `install`). In a scratch folder outside the repository, run headless `claude -p` rounds, as for v0.2:
   - round 1: `/thesis:start` with the entry "nothing", then `/thesis:ideate` with an interest. Expect: 3–5 candidates, every check scored with evidence, every named paper in the catalogue, the searches logged, the checker passing, nothing invented;
   - round 2: `/thesis:proposal` on the chosen candidate. Expect: `drafts/proposal.md` with the pack's sections, `verify` all OK, every number found by `claims`, research questions handed to `literature`.
   Fix what the rounds expose, with a test for each bug, and run the round again.
10. **Release v0.3.0:** the version in `plugin.json`; `CHANGELOG.md` (`[0.3.0]` with Added, Changed, Fixed and the install test); the status lines in `README.md` and `AGENTS.md`; a tag and a GitHub release titled "v0.3.0: Ideas and proposal", with the sections used for v0.2.0 (intro, What is new, Install or update, How it was tested, Known limits, a link to the changelog).

## 5. Rules that still hold

- Nothing personal in this repository: no real thesis, student, supervisor or their preferences. The demo is fictional; its sources are real and checked.
- University specifics live in the pack, never in a skill.
- Every paper named anywhere (a candidate, a one-pager, the proposal) is resolved by `lit.py` against its registered record. No invented citations, and no "novel" claims.
- The students choose the topic; the kit proposes, checks and records.
- Plain English, short sentences, checkable steps.
- Every change goes in `CHANGELOG.md` under `[Unreleased]`; every settled decision goes in `decisions.md`.

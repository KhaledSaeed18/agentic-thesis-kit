# Plan for v0.4: Supervisor and progress

Status: carried out in v0.4.0, released on 2026-12-07. Written 2026-12-07, after v0.3.0 was released and the repository moved to the `mcce-lab` organization, as the working brief for v0.4. The eight decisions of section 3 were settled on 2026-12-07 with their recommendations, as D37–D44 in [`decisions.md`](decisions.md), which also fix the formats of the records, rules and questions.

**Done when** (design section 14): meeting notes become rules the other modules follow. Shown on the demo thesis, and by an install test from GitHub.

## 1. What v0.4 adds

| Skill | Needs | Makes | Can import instead |
|---|---|---|---|
| `supervisor` | what the supervisor said or sent: notes typed after a meeting, a photo of handwritten notes, a transcript or summary of a voice message, an email, a report returned with comments | one dated record per exchange in `log/meetings/`; new or changed rules in `rules/supervisor.md`, each with the skills it applies to and the record it came from; answered and new questions in `log/questions.md`; the actions agreed, with who does them; any `thesis.yaml` setting a rule implies, changed only with the students' agreement. Before an exchange: the questions to ask, the snapshot to send, and a draft message for the students to send themselves | a folder of old meeting notes or emails, brought in one exchange at a time |
| `progress` | the workspace's logs: `log/CHANGELOG.md`, the meeting records, the questions, git commits (if the workspace is a git repository), the drafts' change lists, the search log, the report's snapshots and checks | a weekly summary in `log/progress/`: what was done (each item pointing to its evidence), meetings and rules, open questions and actions, what is next, what is blocked. It doubles as the agenda for the next meeting | — |

Both are Agent Skills (`skills/supervisor/SKILL.md`, `skills/progress/SKILL.md`), like the others.

**What "the other modules follow" means.** The skills already read `rules/supervisor.md` before they work (`write`, `ideate`, `proposal`, `literature`, `status`). v0.4 makes that reliable and checkable:
- every rule names the skills it applies to (or `all`), so each skill reads the rules meant for it;
- a rule that maps to a workspace setting (D17: `report: table_design`, `keep_tables_whole`, `figure_width`) names the setting, and the checker reports a setting that does not match its rule;
- a rule that an engine check can test names the check; the rest are marked `people`, and `status` lists them before a report is sent;
- a replaced rule is never deleted: it is marked with the rule that replaced it and when, so the history stays.

## 2. What already exists

- **The workspace** (`kit.py init`) already makes `rules/supervisor.md` (a table: ID, rule, source), `rules/project.md`, `log/CHANGELOG.md` and an empty `log/meetings/` folder. Nothing writes to `log/meetings/` yet, and the rules table has no "applies to" or "check" column.
- **`status`** already reads `rules/supervisor.md` ("the newest rules, and any marked as open questions") and the newest file in `log/meetings/`. Open questions have no file of their own yet.
- **The rule layers** (design section 6): template, program, supervisor, project. A supervisor rule that would change the template is never applied silently: the kit stops and asks. That stays.
- **D17:** a supervisor's table design is a workspace setting, not a pack rule.
- **The pack** (`packs/liu-mcce/pack.yaml`) says the students meet their supervisor weekly, and that weekly progress is 30% of Part A's grade. It names no format for meetings or progress reports. A `progress:` block (step 2) records that and gives the kit's default.
- **The demo** (`examples/demo-thesis/rules/supervisor.md`) has three fictional rules from a "demo meeting" with no record behind them, and no `log/` folder.
- **The design** names the module `supervisor` (section 7) but the command `/thesis:meeting` (section 8). Decision 1 settles it.

## 3. Decisions to settle

Each had a recommendation. All eight were settled on 2026-12-07 with their recommendations, as D37–D44.

1. **The skill's name.** Recommended: `supervisor` (`/thesis:supervisor`), as in design section 7. It covers emails, messages and comments as well as meetings, which `meeting` does not. Section 8's `/thesis:meeting` is corrected. Students can still say "the supervisor said …" and the skill starts from that.
2. **One record per exchange, in one folder.** Recommended: `log/meetings/YYYY-MM-DD-<slug>.md` for every exchange with the supervisor, whatever the channel, with fixed fields:
   - date, channel (meeting, email, message, voice message, comments on a report), who took part (roles, not only names);
   - what was reviewed: a snapshot by its name and SHA-256 (snapshots are already read-only, so they are named, not copied);
   - where the notes come from (typed notes, a photo, a transcript, the students' summary) and who wrote them;
   - what was said, in the students' words, with each point that decides something ending in `→ S7` (the rule it became), `→ Q3` (the question it answers) or `→ no rule`;
   - actions: what, who, by when.
   A file the supervisor sent back (a commented report, a marked-up PDF) is kept next to the record, in `log/meetings/YYYY-MM-DD-<slug>/`, unchanged and read-only (the guard hook is extended to cover these folders). The kit keeps text, not recordings: a voice message comes in as the students' transcript or summary (it has no speech-to-text). `log/meetings/README.md` describes the format, as `notes/README.md` does for notes.
3. **Rules with a scope, a check and a history.** Recommended: `rules/supervisor.md` becomes a table with the columns ID, Rule, Applies to (skills, or `all`), Check (an engine check, a `thesis.yaml` setting, or `people`), Source (the record's file) and Status (`active`, or `replaced by S9, 2026-12-14`, or `withdrawn, 2026-12-14`). IDs are never reused. `rules/project.md` gets the same columns, so both layers read alike. A rule the students only think they heard is not a rule: it becomes a question (decision 4) until the supervisor confirms it.
4. **Questions have their own file.** Recommended: `log/questions.md`, one line per question `Q<n>`, with its status: `open`; `asked` (the record where it was asked); `answered` (the record of the answer, and the rule it became, if any). `status` lists the open ones; `progress` puts them on the next agenda.
5. **An engine module for records, rules and questions.** Recommended: `engine/supervisor.py`, so `kit.py` stays the workspace's maker and `lit.py` the sources' engine. Commands:
   - `new` (a record's skeleton, never overwrites), `rule add|replace|withdraw`, `ask` and `answer` (the only commands that edit, each one table row and one log line);
   - `check`, which reports and never edits (D27): every rule has a source record that exists; every `→ S…` and `→ Q…` in a record exists; IDs are unique and never reused; a replaced rule points to a rule that exists; every answered question points to a record; a rule whose check is a `thesis.yaml` setting matches that setting; a rule's "applies to" names real skills.
   - `word.py comments FILE`: lists the comments and tracked changes of a returned Word file, with where each sits (heading, page), read through Word only (D10) and never changing the file. The students then decide, with `write` or `report`, what to change in the working report; the kit does not accept tracked changes for them, because the returned copy is older than the working report.
6. **Progress: facts from the engine, words from the skill.** Recommended: `kit.py progress [--week YYYY-Www]` gathers the week's facts (changelog lines, commits by author, meeting records, rules added or replaced, questions opened and answered, drafts changed, searches logged, sources included, snapshots, check results) and prints them; the skill writes `log/progress/YYYY-Www.md` from them, in the pack's sections. Every "done" item points to its evidence (a log line, a commit, a file); the kit never estimates hours and never adds work that left no trace. In a pair, commits are listed by author only as facts, never as a judgement of who did more. The pack's `progress:` block gives the period and the sections; the LIU pack's default: Done, Meetings and rules, Open questions and actions, Next, Blocked.
7. **The kit never sends anything.** Recommended: before an exchange, `supervisor` prepares what to send (the snapshot and its PDF from `report`, the open questions, a short draft message) and the students send it themselves; afterwards the record says what was sent, when and by which channel. This keeps the students as the authors of every message to their supervisor.
8. **Older workspaces are brought up to date, never overwritten.** Recommended: `kit.py update` adds the files and folders a newer kit makes (`log/meetings/README.md`, `log/questions.md`, `log/progress/`, and `ideas/README.md` for workspaces made by 0.2), adds the new columns to `rules/*.md` while keeping every row, and sets `kit_version` only after the students agree. It changes nothing else and lists what it did. `status` suggests it when `kit_version` is older than the kit.

Out of scope for v0.4: speech-to-text for voice messages; sending emails or messages; reading a supervisor's email account or chat; accepting tracked changes into the report; a Word or PDF export of the progress summary (Markdown only; note it as a known limit); the `agents/` subagents (design section 8, still planned).

## 4. Steps

Small commits. Run the unit tests after every engine change, and the leak check (`py -I scripts/leak_check.py`) after every new file. Nothing from a real supervisor, meeting or message goes into this repository: every example is the fictional demo's.

1. **Settle decisions 1–8** above (record D37 onwards; update `design.md` sections 6, 7, 8, 10, 11 and 14).
2. **Pack:** a `progress:` block in `packs/liu-mcce/pack.yaml` (weekly meetings, weekly progress as 30% of Part A's grade, both from the public guide; the default sections, marked as the kit's, since the guide gives no format). If a new program rule is needed, add it to `rules.md` with an ID and a source. Document the block in the pack README and design section 11.
3. **Engine:**
   - `engine/supervisor.py` (decision 5), with unit tests in `engine/tests/` that need no network or Word.
   - `kit.py`: `init` writes the new files (`log/meetings/README.md`, `log/questions.md`, `log/progress/`) and the new rules columns; `progress` (decision 6); `update` (decision 8); `status` shows the last exchange, open questions, open actions, active rules and the newest progress summary. Tests for each.
   - `word.py comments` (decision 5), with a case in the Word self-test (`engine/selftest.py`) on a test copy with a comment and a tracked change made through Word.
4. **Skill `supervisor`:** `skills/supervisor/SKILL.md`. Two paths:
   - **After an exchange:** read the rules, `log/questions.md` and the last record; take in what the students give (typed, a photo read and transcribed for them to confirm, a transcript, an email, a returned file through `word.py comments`); write the record with `supervisor.py new`; for each point that decides something, propose a rule (with its scope and check), a question answered, or an action, and add each only after the students agree; a rule that would change the template stops and asks; a rule that implies a `thesis.yaml` setting is applied only after the students agree, with a log line; run `supervisor.py check`.
   - **Before an exchange:** the open questions and actions, what changed since the last exchange (from `progress`), the snapshot and PDF to send (from `report`), and a short draft message; the students send it; the record is written when they say it went.
5. **Skill `progress`:** `skills/progress/SKILL.md`. Run `kit.py progress`; write `log/progress/YYYY-Www.md` in the pack's sections, every item with its evidence; list what is next from the part's deliverables and the stage (as `status` does); offer it as the next meeting's agenda.
6. **Make the other skills follow the rules:** `write`, `report`, `literature`, `ideate`, `proposal` and `audit` read the active rules whose "applies to" names them or `all`, and say which ones they followed; `report`'s checks run `supervisor.py check` with the rest; `status` lists the rules marked `people` before a report is sent, and suggests `kit.py update` for an older workspace.
7. **Hook the skills in:** `start` (the brief lists `/thesis:supervisor` and `/thesis:progress`; the folders table gets `log/`); `status` (what is next after a meeting: open actions, rules not yet applied); `kit.py`'s generated brief; `README.md`, `engine/README.md`, design sections 7, 8 and 10.
8. **Demo thesis** (`examples/demo-thesis/`), fictional supervisor and meetings:
   - `log/meetings/`: two fictional exchanges, a meeting that sets the three existing demo rules (S1–S3 get their record) and an email with comments on a chapter that replaces one rule and answers a question;
   - `rules/supervisor.md` in the new columns, one rule replaced; `log/questions.md` with an open, an asked and an answered question;
   - `log/progress/`: one weekly summary built from the demo's own logs;
   - `supervisor.py check`: PASS. Update the demo README and the counts the tests expect.
9. **Checks before each push:** `py -m unittest discover -s engine/tests`; `claude plugin validate .` (one known warning: the root `CLAUDE.md`); `py -I scripts/leak_check.py --commits` (the pre-push hook runs it); on the demo, `supervisor.py check`, `ideas.py check`, `lit.py verify`, `lit.py check-notes` and `lit.py claims` on Chapter 1 and the proposal; the Word self-test, since `word.py` changes.
10. **Install test from GitHub,** after pushing, before the release. Bump the version in `.claude-plugin/plugin.json` first. In a scratch folder outside the repository, headless `claude -p` rounds, as for v0.3:
    - round 1: `/thesis:start`, then `/thesis:supervisor` with a fictional meeting's notes and a fictional email (one rule that sets the table design, one that would change the template, one unclear point). Expect: two records, the rules with scope and check, the unclear point as a question, the template-changing rule stopped and asked about, the table-design setting proposed and not applied without a yes, `supervisor.py check` PASS;
    - round 2: `/thesis:progress` for that week. Expect: a summary where every item has evidence, the open question and actions listed, nothing invented;
    - round 3: `kit.py update` on a workspace made by 0.3, then `/thesis:status`. Expect: the new files added, every existing row kept, nothing else changed.
    Fix what the rounds expose, with a test for each bug, and run the round again.
11. **Release v0.4.0:** the version in `plugin.json`; `CHANGELOG.md` (`[0.4.0]` with Added, Changed, Fixed and the install test); the status lines in `README.md` and `AGENTS.md`; a tag and a GitHub release titled "v0.4.0: Supervisor and progress", in the format of v0.3.0.

## 5. v0.3 follow-ups folded in

From the v0.3 hand-over; none blocks v0.4, each is small:
- `start`: its first steps (the parent-folder check, reading `pack.yaml`) use only Read and Glob, so they work under restricted permissions.
- The catalogue drops honorifics ("Dr.", "Prof.") from literal-name authors, so a candidate's reference line no longer shows them. With a test.
- A 0.2 workspace gets `ideas/README.md` through `kit.py update` (decision 8).
- `npx skills add` installs the skills but not `engine/`: the README says so, and says the engine-backed skills need the plugin install. A real fix is left for later.

## 6. Rules that still hold

- Nothing personal in this repository: no real thesis, student, supervisor, meeting, message or their preferences. The demo is fictional.
- University specifics live in the pack, never in a skill.
- A supervisor's rule narrows the template and the program; it never changes the template without the students and the supervisor agreeing.
- The students decide: the kit proposes rules, settings and stage changes, and applies each only after a yes. It never sends a message for them.
- Every record, rule and progress item points to its evidence. Nothing is invented.
- Plain English, short sentences, checkable steps.
- Every change goes in `CHANGELOG.md` under `[Unreleased]`; every settled decision goes in `decisions.md`.

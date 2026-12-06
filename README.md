# agentic-thesis-kit

Agent skills and a Claude Code plugin that take a student's thesis from the first idea to the finished report, written in the university's own Word template.

> **Status: design stage.** Nothing is installable yet. The plan is in [`docs/design.md`](docs/design.md) and the decisions so far are in [`docs/decisions.md`](docs/decisions.md).

## What it will do

The kit is a set of modules. A student can start at any of them: from nothing, from an idea, from a reading list, or with only the report left to write.

| Module | Starts from | Gives you |
|---|---|---|
| **ideate** | a course or an interest | candidate topics, checked for feasibility and novelty, as one-page summaries for the first supervisor meeting |
| **proposal** | a chosen topic | a topic proposal with its first sources |
| **literature** | a topic | a searched, downloaded and catalogued set of papers and articles, notes with exact numbers, and the gaps |
| **audit** | a set of sources | a check that each source is real, its venue is right and each claim matches the source |
| **write** | an outline and sources | chapter drafts that are sourced, verified, edited and checked for overlap |
| **report** | finished drafts | the report in the university's Word template: styles, captions, cross-references and references done by Word itself, then audited |
| **supervisor** | meetings and feedback | a meeting log, open questions, and feedback turned into rules the other modules follow |

Planned later: experiments, figures, presentation slides, defense preparation.

## How it is built

- **The kit and your thesis stay apart.** You install the kit once and update it. Your thesis lives in your own private folder (a "workspace"), which the kit creates and never overwrites when it updates.
- **University rules live in packs.** Everything that belongs to one university or program (its Word template, its chapters, its course rules) sits in one folder under `packs/`. A new template or another university means a new or updated pack, not a change to the kit. The first pack is for the M.S. in Computer and Communication Engineering (MCCE) at Lebanese International University.
- **Claude Code first, other agents welcome.** The skills follow the open [Agent Skills](https://agentskills.io) format, so other agents can use them. Hooks and subagents add extra safety in Claude Code.
- **Windows first.** The report module drives desktop Microsoft Word on Windows, so Word itself does every style, caption and reference. macOS support comes later.

## Principles

- **The thesis is the student's work.** The kit finds sources, checks claims and keeps the format right. Choices and judgement stay with the students, and the drafts mark the places only they can fill.
- **No invented citations.** Every citation points to a source the kit has found and checked.
- **The template is read-only.** The kit works in copies and never changes the template's styles or layout.
- **Honest about AI.** Follow your university's policy on AI use. The kit does not try to fool AI detectors.

## Licence

[Apache License 2.0](LICENSE). University templates shipped in packs belong to their universities and are not covered by it; see [`NOTICE`](NOTICE).

This is an independent project, not an official tool of Lebanese International University or any other university.

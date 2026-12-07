<p align="center">
  <img src="assets/brand/thesis-icon.svg" alt="The kit's icon: a page joined to four coloured nodes, with a spark in the corner" width="144" height="144">
</p>

<h1 align="center">agentic-thesis-kit</h1>

<p align="center">
  Agent skills and a Claude Code plugin that take a student's thesis from the first idea to the finished report, written in the university's own Word template.
</p>

<p align="center">
  <a href="#install"><b>Install</b></a>
  ·
  <a href="examples/demo-thesis/">Demo thesis</a>
  ·
  <a href="docs/design.md">Design</a>
  ·
  <a href="docs/decisions.md">Decisions</a>
  ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

<p align="center"><sub>Part of <a href="https://github.com/mcce-lab">MCCE Lab</a></sub></p>

> **Status: version 0.5.0.** The `start`, `doctor`, `status`, `ideate`, `proposal`, `literature`, `audit`, `write`, `report`, `supervisor`, `progress`, `experiments` and `figures` skills work on Windows with desktop Word and the LIU MCCE pack; see the [demo thesis](examples/demo-thesis/). The next version is not planned yet; design section 14 lists what is left. The plan is in [`docs/design.md`](docs/design.md) and the decisions so far are in [`docs/decisions.md`](docs/decisions.md).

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
| **supervisor** | meetings, emails, messages and a report returned with comments | one record per exchange, the open questions and actions, and feedback turned into rules the other modules follow, each with how it is checked; before a meeting, what to send and a draft message (the students send it) |
| **progress** | what the workspace logged | the week's progress summary, every item with its evidence, which doubles as the next meeting's agenda |
| **experiments** | the research questions, the data and the students' code | a plan written before the runs, a register of datasets with their licences and hashes, every run recorded (failed ones too) with its code commit and environment, result tables from the runs, and a check that every result in the text matches its run |
| **figures** | the recorded runs, a design to draw, the students' own drawings | plots made by scripts in the template's font and size, diagrams drawn or scripted, each with a record of what it was made from, and a check for stale, blurry, uncredited or unused figures |

Planned later: experiments, figures, presentation slides, defense preparation.

## Install

You need Windows, desktop Microsoft Word, Python 3.11 or later (with the `py` launcher) and Claude Code. In Claude Code:

```
/plugin install thesis --marketplace mcce-lab/agentic-thesis-kit
```

Or from a terminal, in two steps:

```powershell
claude plugin marketplace add mcce-lab/agentic-thesis-kit
claude plugin install thesis@agentic-thesis-kit
```

Then make an empty folder for your thesis, open it in Claude Code and type `/thesis:start`. The kit checks your machine (`/thesis:doctor` installs the Python packages it needs, after asking) and sets up your workspace. After that, `/thesis:status` says where you are, `/thesis:ideate` finds and checks topic candidates for your first supervisor meeting, `/thesis:proposal` writes the proposal for the topic you chose, `/thesis:literature` finds, checks and notes your sources, `/thesis:write` writes a chapter from them, `/thesis:audit` checks every source and every number before you hand it in, `/thesis:report` places the chapter in your university's Word template and checks it, `/thesis:supervisor` keeps what your supervisor says and turns it into rules the other skills follow, `/thesis:progress` writes the week's summary, `/thesis:experiments` plans and records your experiments and makes the results tables, and `/thesis:figures` makes the plots and diagrams.

To update the kit, run `claude plugin marketplace update agentic-thesis-kit`, then `claude plugin update thesis@agentic-thesis-kit`. A workspace made by an older version gets the newer folders and files with `kit.py update` (`/thesis:status` suggests it): `update --dry-run` shows what it would add, and `update --set-version --brief` also rewrites the workspace's brief, `AGENTS.md`, keeping the old one in `.cache/`.

Other agents can use the same skills with `npx skills add mcce-lab/agentic-thesis-kit`, without the Claude Code safety hook. That route installs the skills only: the `ideate`, `proposal`, `literature`, `audit`, `report`, `supervisor`, `progress`, `experiments` and `figures` skills also need the kit's `engine/` folder, which it does not install, so use the plugin install above for them.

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

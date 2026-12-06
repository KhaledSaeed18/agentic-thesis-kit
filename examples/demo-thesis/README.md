# Demo thesis: lightweight intrusion detection for home IoT networks

A fictional thesis, used to test the kit and to show what a workspace holds. The thesis, its team and its supervisor are invented. **Its sources are real**: each was checked on 2026-12-06 against its own record (Crossref, DataCite, arXiv or the publisher's page), and every number in the draft comes from a note that says where it is in the source.

## What is here

| Path | What it holds |
|---|---|
| `sources/references.bib` | five checked entries: Mirai, N-BaIoT, Kitsune, CICIoT2023, IoT-23 |
| `sources/SOURCES.md` | where each open copy is, and how each entry was checked |
| `notes/` | one note per source: facts with IDs, and where each is in the source |
| `drafts/ch1_introduction.md` | Chapter 1, in the kit's draft format: citations, cross-references, a figure, a table, abbreviations |
| `drafts/figures/home_network_ids.svg` | the chapter's figure, drawn for the thesis |
| `rules/supervisor.md` | three invented supervisor rules, to show the format |

The PDFs are not in the repository. Download the open copies listed in `sources/SOURCES.md` into `sources/papers/` (they stay out of git).

## Try it

On Windows with desktop Word and the kit installed (or loaded with `claude --plugin-dir <kit folder>`):

1. Make an empty folder, open it in Claude Code and run `/thesis:start`: entry point "I only need to write the report", pack `liu-mcce`, Part A, the title "Lightweight Intrusion Detection for Home IoT Networks".
2. Copy `sources/`, `notes/`, `drafts/` and `rules/` from here into the new workspace (the copies replace the empty files `start` made).
3. Download the PDFs into `sources/papers/`.
4. Ask for Chapter 1 to be placed: `/thesis:report place drafts/ch1_introduction.md as Chapter 1`. Or have the kit write its own Chapter 1 from the notes first, with `/thesis:write`.

The placed chapter passes the audit and the link check (`word.py check`).

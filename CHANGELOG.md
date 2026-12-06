# Changelog

All notable changes to this project are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-06

### Added

- Install test (2026-12-06): the plugin was installed from GitHub (`claude plugin marketplace add` and `claude plugin install`) and run headless in a fresh folder. `/thesis:start` made the workspace. `/thesis:report` placed the demo's Chapter 1 through a test copy, with the audit and the link check passing on the copy and on the report, then ran the overlap check, saved a snapshot and logged it. The hook blocked a write into the template copy, a `.docx` written as text, a delete and an unlock, and let a normal note through. This meets v0.1's "done when".

- Plugin icon (2026-12-06): `.claude-plugin/icon.png`, made from `assets/brand/thesis-icon.svg`. It follows the MCCE site's icon (same tile, cross and palette), with a page as its hub and a spark in the corner; `assets/brand/README.md` describes the family (D22). The icon also heads the README. `claude plugin validate .` no longer warns about a missing icon.

- Word engine (2026-12-06), `engine/`: ported file by file from the maintainer's earlier work and cleaned. Every style, caption format, chapter title, list title and the template's hash now come from the pack's profile; built-in styles are found by Word's built-in style constants; paths and report settings come from the workspace's `thesis.yaml` (`workspace.py`). It places Markdown chapter drafts (`place_draft.py`), keeps citations and the reference list as Word cross-references (`refs.py`, `bib.py`, IEEE), audits a report against the template (`audit.py`), checks every link (`xrefs.py`), exports PDF pages (now also one chapter's, `pdf --chapter N`) and saves read-only snapshots (`word.py`). `selftest.py` runs nine groups of checks on copies of a pack's template, with two real papers (`tests/selftest.bib`) and two test drafts; `requirements.txt` and `README.md` document it.

- `engine/kit.py` (2026-12-06): `doctor` (Windows, Python, packages, Word, Git; installs only with `--install`), `packs`, `init` (creates a workspace and never overwrites a file) and `status`.

- Skills (2026-12-06): `start`, `doctor`, `status`, `write` (with `pdftext.py` and `overlap_check.py`, made generic) and `report`, in the Agent Skills format. A PreToolUse hook (`hooks/guard.py`) keeps the template copy and the snapshots read-only and Word files out of text editing.

- Demo thesis (2026-12-06), `examples/demo-thesis/`: a fictional thesis on lightweight intrusion detection for home IoT networks, with five real, checked sources, a note per source, a Chapter 1 draft with a figure and a table, and invented supervisor rules. The PDFs stay out of git. On Windows, following the skills, its Chapter 1 was placed in the LIU template and passes the audit and the link check.

- Decisions D16–D21 (2026-12-06): references as the template's numbered list with Word cross-references, IEEE only in v0.1; a supervisor's table design is a workspace setting; the workspace keeps a read-only template copy; the engine runs with `py`, not `py -I`; the workspace module is named `start`; Word sessions release every document object before Word quits.

- LIU MCCE pack (2026-12-06), `packs/liu-mcce/`: the CCE 2025–2026 Word template, copied byte for byte (SHA-256 `94b7903b…ad3bcd`); its profile (`profile.yaml`: styles, built-in styles by Word's constants, caption formats, chapters, lists, self-test anchors), read from the template through Word, read-only; a guide to the template (`guide.md`), with no thesis's personal values and no supervisor's decisions; the program (`pack.yaml`) and its rules with IDs (`rules.md`), taken only from the public MCCE thesis guide; and a README on where the template comes from and how to replace it.

- Plugin skeleton (2026-12-06): `.claude-plugin/plugin.json` (plugin `thesis`, version 0.1.0) and `.claude-plugin/marketplace.json` (marketplace `agentic-thesis-kit`, with this repository's root as its one plugin, `"source": "./"`). `claude plugin validate .` passes; its remaining warnings are the missing icon and the root `CLAUDE.md`, which is meant for contributors, not for the plugin.

- Decisions D11–D15 (2026-12-06): students install the kit and do not clone it; the plugin is named `thesis`; the Python engine ships inside the plugin; Word is tested on one machine first; a fictional demo thesis and public sources for the LIU pack. `docs/design.md` section 8 now describes how a student installs and uses the kit.

- Project started (2026-12-06): README, Apache-2.0 licence and NOTICE, the agent brief (`AGENTS.md`, `CLAUDE.md`), the design (`docs/design.md`), the decision log (`docs/decisions.md`), and a leak check that runs before every push (`scripts/leak_check.py`, `.githooks/pre-push`).

### Changed

- The `report` skill now says to write each engine command out in full, one command per call (2026-12-06). In the install test, an agent put the command in a shell variable, which permission checks cannot see through.

### Fixed

- A Python reference to a document from a Word session that had quit made the next session crash or hang. `WordSession` now detaches every document it handed out before it quits Word (D21).

[Unreleased]: https://github.com/KhaledSaeed18/agentic-thesis-kit/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/KhaledSaeed18/agentic-thesis-kit/releases/tag/v0.1.0

# Changelog

All notable changes to this project are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Plugin skeleton (2026-12-06): `.claude-plugin/plugin.json` (plugin `thesis`, version 0.1.0) and `.claude-plugin/marketplace.json` (marketplace `agentic-thesis-kit`, with this repository's root as its one plugin, `"source": "./"`). `claude plugin validate .` passes; its remaining warnings are the missing icon and the root `CLAUDE.md`, which is meant for contributors, not for the plugin.

- Decisions D11–D15 (2026-12-06): students install the kit and do not clone it; the plugin is named `thesis`; the Python engine ships inside the plugin; Word is tested on one machine first; a fictional demo thesis and public sources for the LIU pack. `docs/design.md` section 8 now describes how a student installs and uses the kit.

- Project started (2026-12-06): README, Apache-2.0 licence and NOTICE, the agent brief (`AGENTS.md`, `CLAUDE.md`), the design (`docs/design.md`), the decision log (`docs/decisions.md`), and a leak check that runs before every push (`scripts/leak_check.py`, `.githooks/pre-push`).

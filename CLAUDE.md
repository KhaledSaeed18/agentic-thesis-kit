@AGENTS.md

## Claude Code notes

- The repository root is both the plugin and its marketplace (`.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, `docs/design.md` section 8). Run `claude plugin validate .` before every push, and check a change to the layout against the current Claude Code plugin docs.
- Use subagents for wide reading (many papers, many files) so the main context stays small.

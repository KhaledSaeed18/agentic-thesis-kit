@AGENTS.md

## Claude Code notes

- The repository root is planned to be both the plugin and its marketplace (`.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, `docs/design.md` section 8). Check the layout against the current Claude Code plugin docs before creating it.
- Use subagents for wide reading (many papers, many files) so the main context stays small.

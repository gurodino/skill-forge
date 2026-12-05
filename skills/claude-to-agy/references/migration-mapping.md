# Claude & Cursor → Antigravity Mapping Reference

Load this file only when handling custom hooks, MCP configs, or manual overrides after running `convert_claude.py`.

| Legacy Source | Antigravity Target | Key Adaptation Rule |
| :--- | :--- | :--- |
| `.claude/commands/<cmd>.md` | `skills/<cmd>/SKILL.md` | Adds required `name` & `description` YAML frontmatter; replaces `$ARGUMENTS` with natural prompt parameters. |
| `.claude/skills/<name>/SKILL.md` | `skills/<name>/SKILL.md` | Splits Markdown bodies `>22 KB` into `references/*.md` to prevent Antigravity's `24,000-byte` preload truncation; marks `scripts/*` `0755`. |
| `.claude/agents/<name>.md` | `agents/<name>.md` | Adds `mainAgent: true`, `subagent: true`, `commandExecutionPolicy: sandbox`. |
| `.cursor/rules/<name>.mdc` | `rules/<name>.md` | Converts `globs` array into Antigravity's required comma-separated string (`"**/*.ts, **/*.tsx"`). |
| `.mcp.json` | `mcp_config.json` | Renames root file to `mcp_config.json`; moves user secrets into `mcpServers.<server>.variables`. |
| `.claude-plugin/plugin.json` | `plugin.json` | Strips forbidden prefixes (`Claude`, `Antigravity`, `Gemini`, `Cursor`) and caps `suggestedPrompts` at `3`. |

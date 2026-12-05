---
name: claude-to-agy
description: >-
  Converts Claude Code (.claude/commands, .claude/skills, .claude/agents) and
  Cursor (.cursor/rules) configurations into strictly compliant Google Antigravity
  plugins or .agents/skills bundles, auto-splitting files over 24KB into
  references/. Use when porting, migrating, or adapting Claude or Cursor skills to
  Antigravity. Don't use for auditing token budgets alone (use budget-doctor) or
  linting an already-converted plugin (use skill-lint).
license: Apache-2.0
---

# Skill Forge — Claude & Cursor → Antigravity Converter (`/claude-to-agy`)

Automatically port `.claude` commands, skills, subagents, and `.cursor` rules into a Marketplace-ready Antigravity plugin or `.agents/skills` workspace bundle.

## Workflow

### 1. Preview or Run the Converter Script
Run `scripts/convert_claude.py` as a black box (pass `--dry-run` first if converting in-place on a dirty working tree, or `--output-dir <dir>` to emit a standalone plugin repo):

```bash
python3 <skill-dir>/scripts/convert_claude.py "<source-repo>" \
  --output-dir "<target-dir>" \
  --html "<output-html-path>" \
  --json
```
*(Pass `--workspace-only` if the user wants `.agents/skills/` inside an app repo rather than a standalone `plugin.json` package).*

### 2. Present the Visual Migration Report
When an Artifact Directory is active, write `--html` to `<Artifact Directory Path>/migration_report.html` and embed inline:
`<agent-embed src="file://<Artifact Directory Path>/migration_report.html"></agent-embed>`

### 3. Polish Trigger Descriptions & Validate
After conversion (consult `references/migration-mapping.md` for edge cases like MCP variables or hooks):
1. Review any auto-generated descriptions in `skills/*/SKILL.md` to ensure specific domain keywords and accurate `"Don't use for..."` negative triggers.
2. Run `skill-lint` (or `agy plugin validate --strict`) to confirm zero warnings.

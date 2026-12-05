---
name: budget-doctor
description: >-
  Audits active skills, custom subagents, and MCP servers against Google
  Antigravity's 20,000-token customization budget and 24KB SKILL.md preload
  ceiling, simulating largest-first eviction. Use when skills stop triggering,
  descriptions are bloated, or optimizing token overhead. Don't use for converting
  .claude folders (use claude-to-agy) or schema validation (use skill-lint).
license: Apache-2.0
---

# Skill Forge — 20,000-Token Customization Budget Doctor (`/budget-doctor`)

Prevent silent skill eviction by measuring exact per-skill token costs and 24KB preload limits across workspace and global customizations.

## Workflow

### 1. Run the Budget Analyzer
Execute `scripts/token_budget.py` as a black box (add `--include-global` if diagnosing why a user's workstation skills are being evicted):

```bash
python3 <skill-dir>/scripts/token_budget.py "<repo-or-plugin-dir>" \
  --html "<output-html-path>" \
  --json
```

### 2. Present the Visual Budget Meter
When an Artifact Directory is active, write `--html` to `<Artifact Directory Path>/token_budget.html` and embed inline:
`<agent-embed src="file://<Artifact Directory Path>/token_budget.html"></agent-embed>`

### 3. Trim Evicted or Bloated Items
Consult `references/budget-rules.md` when `status != "HEALTHY"` or `preloadTruncatedSkills` is non-empty:
1. Compress verbose YAML `description` fields in `verboseDescriptionHogs` to `150–320` characters (third-person capability + trigger + concise `"Don't use for..."`).
2. Move reference tables out of any skill in `preloadTruncatedSkills` into `references/`.

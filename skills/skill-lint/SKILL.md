---
name: skill-lint
description: >-
  Validates Antigravity plugin.json manifests, SKILL.md frontmatter, 24KB body
  limits, negative triggers, rule glob strings, hooks.json paths, and 0755 script
  permissions. Use before publishing a plugin, opening a PR, or debugging skill
  validation errors. Don't use for converting .claude folders (use claude-to-agy)
  or workspace-wide 20k token eviction simulation (use budget-doctor).
license: Apache-2.0
---

# Skill Forge — Strict Plugin & Skill Linter (`/skill-lint`)

Catch every Marketplace and `agy plugin validate --strict` failure before publishing.

## Workflow

### 1. Execute the Linter
Run `scripts/lint_plugin.py` directly as a black box:

```bash
python3 <skill-dir>/scripts/lint_plugin.py "<plugin-or-repo-root>" --strict --json
```

### 2. Fix Findings by Severity
1. **`error` (Loader Blockers):** Fix immediately—invalid `plugin.json` keys, non-kebab-case `name`, `suggestedPrompts > 3`, mismatched `SKILL.md` folder names, or YAML array `globs` in `rules/*.md`.
2. **`warning` (Marketplace Blockers):** Strip leading `"Antigravity"` / `"Claude"` / `"Gemini"` / `"Cursor"` from `name`/`displayName`, split `>24,000` byte `SKILL.md` bodies into `references/`, replace `${PLUGIN_ROOT}` in `hooks.json` with `./scripts/...`, and `chmod 0755` helper scripts.
3. **`note` (Best Practices):** Add `"Don't use for..."` negative triggers to prevent false activations.

---
name: skill-scaffold
description: >-
  Scaffolds a new Antigravity skill directory complete with compliant SKILL.md
  frontmatter, negative triggers, progressive disclosure references/, and an
  executable 0755 starter script. Use when creating a brand-new skill or plugin
  from scratch. Don't use for converting existing .claude skills (use claude-to-agy)
  or linting existing skills (use skill-lint).
license: Apache-2.0
---

# Skill Forge — Native Skill Scaffolder (`/skill-scaffold`)

Generate clean, token-efficient Antigravity skills with black-box `scripts/` and progressive disclosure `references/` in one command.

## Workflow

1. Run `scripts/scaffold_skill.py` with the desired skill name, parent directory (`skills` for a plugin repo, or `.agents/skills` for a workspace skill), and concise trigger description:

```bash
python3 <skill-dir>/scripts/scaffold_skill.py "<skill-name>" \
  --dir "<skills-dir>" \
  --description "<what it does>. Use when <trigger>. Don't use for <exclusion>."
```

2. Customize `SKILL.md`, implement the deterministic logic inside `scripts/`, and verify with `skill-lint`.

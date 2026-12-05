<div align="center">

<img src="assets/logo.svg" width="96" height="96" alt="Skill Forge Logo" />

# Skill Forge

**Convert `.claude` and `.cursor` skills into native Google Antigravity plugins, eliminate silent 20,000-token skill evictions, auto-split 24KB files, and pass `--strict` Marketplace validation.**

[![CI & Strict Spec](https://github.com/gurodino/skill-forge/actions/workflows/ci.yml/badge.svg)](https://github.com/gurodino/skill-forge/actions/workflows/ci.yml)
[![Antigravity Plugin v1](https://img.shields.io/badge/Antigravity-Native_Plugin_v1-38bdf8)](https://antigravity.google/docs/plugins/)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_Dependencies-34d399)](https://github.com/gurodino/skill-forge)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-818cf8)](./LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/gurodino)

[**English**](./README.md) · [**한국어 문서 (Korean)**](./README.ko.md) · [**Pro & CI Governance**](./COMMERCIAL.md) · [**Companion: Code Atlas**](https://github.com/gurodino/code-atlas)

<br />

<img src="assets/hero-preview.svg" width="100%" alt="Skill Forge Before and After Preview" />

</div>

---

## The Problem with Copy-Pasted Claude Skills in Google Antigravity

90% of "ported" skill collections silently break inside **Google Antigravity** because of three runtime rules:
1. **20,000-Token Customization Eviction:** All active skills share a `20,000`-token budget. When bloated Claude descriptions exceed it, Antigravity **evicts the largest skills first**, stripping their descriptions so autonomous triggering stops working.
2. **24,000-Byte Preload Truncation:** Inline preloaded `SKILL.md` bodies are truncated at `24 KB` unless deep tables are offloaded to `references/`.
3. **Strict v1 Manifest & Marketplace Rules:** Leading brand names (`"Claude ..."`, `"Antigravity ..."`), YAML array `globs`, `${PLUGIN_ROOT}` in `hooks.json`, or `0644` scripts fail `agy plugin validate --strict`.

**Skill Forge** fixes all three automatically with zero external dependencies.

---

## 1-Command Installation

```bash
# Install as a native Google Antigravity plugin (4 skills + migration-auditor subagent)
agy plugin install https://github.com/gurodino/skill-forge

# Or install via the universal Agent Skills CLI
npx skills add gurodino/skill-forge
```

---

## Included Skills & Subagent

| Slash Command | What It Does | Output |
| :--- | :--- | :--- |
| **`/claude-to-agy`** | Converts `.claude/commands`, `.claude/skills`, `.claude/agents`, and `.cursor/rules` into native Antigravity `plugin.json` + `skills/` + `references/` (auto-splitting files `>22 KB`) | Interactive `<agent-embed>` Migration Report + Ready-to-Install Plugin |
| **`/budget-doctor`** | Audits workspace & global skills against the `20,000`-token customization budget and simulates exact largest-first eviction order | Interactive HTML5 Token Budget Meter & Eviction Table |
| **`/skill-lint`** | Validates `plugin.json` v1 schema, Marketplace naming rules, `SKILL.md` bounds, negative triggers, rule `globs`, `hooks.json` paths & `0755` script permissions | CI-Ready `--strict` JSON & Remediation Checklist |
| **`/skill-scaffold`** | Generates a new best-practice skill (`SKILL.md` + `references/` + `0755` black-box `scripts/` starter) | Strict-Compliant Skill Bundle |
| **`migration-auditor`** *(Subagent)* | Read-only dry-run specialist that plans multi-tool (`.claude` + `.cursor` + `.agents`) migrations safely | Zero-Regression Migration Plan |

---

## Standalone CLI Usage

```bash
# 1. Convert an existing .claude / .cursor repository into a native Antigravity plugin
python3 skills/claude-to-agy/scripts/convert_claude.py /path/to/legacy-repo -o /path/to/new-plugin --html migration.html

# 2. Check your 20,000-token customization budget (including global ~/.gemini/config/skills)
python3 skills/budget-doctor/scripts/token_budget.py . --include-global --html budget.html

# 3. Run strict Antigravity Marketplace spec validation in CI
python3 skills/skill-lint/scripts/lint_plugin.py . --strict
```

---

## Ecosystem by [@gurodino](https://github.com/gurodino)

| Plugin | Focus | Install |
| :--- | :--- | :--- |
| [**Code Atlas**](https://github.com/gurodino/code-atlas) | Interactive HTML5 dependency graphs, PR blast-radius radar, onboarding carousels & `A+` architecture scorecards | `agy plugin install https://github.com/gurodino/code-atlas` |
| [**Skill Forge**](https://github.com/gurodino/skill-forge) | `.claude` / `.cursor` → Antigravity converter, 20k token eviction doctor & `--strict` plugin linter | `agy plugin install https://github.com/gurodino/skill-forge` |

If **Skill Forge** saves you hours migrating or debugging skills, please drop a **⭐️ Star** and consider supporting via [**❤️ GitHub Sponsors**](https://github.com/sponsors/gurodino)!

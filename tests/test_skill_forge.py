# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for Skill Forge converter, 20k token budget doctor, linter, and scaffolder."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_mod(name: str, rel: str):
    p = REPO_ROOT / rel
    spec = importlib.util.spec_from_file_location(name, p)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


convert_claude = load_mod("convert_claude", "skills/claude-to-agy/scripts/convert_claude.py")
token_budget = load_mod("token_budget", "skills/budget-doctor/scripts/token_budget.py")
lint_plugin = load_mod("lint_plugin", "skills/skill-lint/scripts/lint_plugin.py")
scaffold_skill = load_mod("scaffold_skill", "skills/skill-scaffold/scripts/scaffold_skill.py")


class TestSkillForgeSuite(unittest.TestCase):
    def test_claude_converter_and_24kb_auto_split(self) -> None:
        with tempfile.TemporaryDirectory() as src_tmp, tempfile.TemporaryDirectory() as out_tmp:
            src = Path(src_tmp)
            out = Path(out_tmp)

            # Create a >26KB .claude/commands/deploy.md with $ARGUMENTS
            cmd_dir = src / ".claude" / "commands"
            cmd_dir.mkdir(parents=True)
            big_section = "\n".join(f"- Step {i}: Verify production rollout gate {i}" for i in range(700))
            (cmd_dir / "deploy-prod.md").write_text(
                f"# Deploy Workflow\n\nDeploy target $ARGUMENTS safely.\n\n## Core Protocol\nRun checks.\n\n## Deep Appendix\n{big_section}\n",
                encoding="utf-8",
            )

            # Create .claude/agents/reviewer.md and .cursor/rules/ts.mdc
            ag_dir = src / ".claude" / "agents"
            ag_dir.mkdir(parents=True)
            (ag_dir / "reviewer.md").write_text("---\ndescription: Audits PRs\n---\nCheck security.\n", encoding="utf-8")

            cur_dir = src / ".cursor" / "rules"
            cur_dir.mkdir(parents=True)
            (cur_dir / "ts-style.mdc").write_text('---\ndescription: TS rules\nglobs: ["**/*.ts"]\n---\nUse strict types.\n', encoding="utf-8")

            report = convert_claude.convert_repository(src, output_dir=out, plugin_mode=True, plugin_name="Claude Deploy Suite")
            self.assertEqual(report["summary"]["skillsConverted"], 1)
            self.assertEqual(report["summary"]["oversizedSkillsAutoSplit"], 1)
            self.assertEqual(report["summary"]["subagentsConverted"], 1)
            self.assertEqual(report["summary"]["rulesConverted"], 1)

            # Validate converted output passes strict Antigravity linter!
            lint_res = lint_plugin.lint_target(out)
            self.assertTrue(lint_res["passedStrict"], f"Converted plugin failed strict lint: {lint_res['findings']}")

    def test_token_budget_eviction_simulation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Create 90 bloated skills to exceed 20,000 tokens
            for i in range(90):
                s_dir = root / "skills" / f"bloated-skill-{i}"
                s_dir.mkdir(parents=True)
                huge_desc = ("Detailed enterprise workflow trigger keyword " * 20).strip() + ". Don't use for other tasks."
                (s_dir / "SKILL.md").write_text(
                    f"---\nname: bloated-skill-{i}\ndescription: >-\n  {huge_desc}\n---\n# Body\n",
                    encoding="utf-8",
                )
            res = token_budget.audit_budget(root)
            self.assertEqual(res["status"], "OVER_BUDGET")
            self.assertGreater(len(res["evictedItems"]), 0)

    def test_scaffolder_creates_strict_compliant_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_skill.scaffold(root / "skills", "api-migrator", "Migrates REST endpoints to v2. Use when upgrading APIs.")
            (root / "plugin.json").write_text(
                json.dumps({
                    "$schema": "https://antigravity.google/schemas/v1/plugin.json",
                    "name": "sample-pack",
                    "displayName": "Sample Pack",
                    "version": "1.0.0",
                    "description": "Sample plugin.",
                }),
                encoding="utf-8",
            )
            lint_res = lint_plugin.lint_target(root)
            self.assertTrue(lint_res["passedStrict"], f"Scaffolded skill failed strict lint: {lint_res['findings']}")


if __name__ == "__main__":
    unittest.main()

# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Self-validation test ensuring Skill Forge itself passes strict Antigravity linting and budget bounds."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestSelfCompliance(unittest.TestCase):
    def test_self_passes_strict_linter_and_budget(self) -> None:
        p_lint = subprocess.run(
            [sys.executable, str(REPO_ROOT / "skills/skill-lint/scripts/lint_plugin.py"), str(REPO_ROOT), "--strict", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        lint_data = json.loads(p_lint.stdout)
        self.assertTrue(lint_data["passedStrict"])

        p_budget = subprocess.run(
            [sys.executable, str(REPO_ROOT / "skills/budget-doctor/scripts/token_budget.py"), str(REPO_ROOT), "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        budget_data = json.loads(p_budget.stdout)
        self.assertEqual(budget_data["status"], "HEALTHY")
        self.assertLess(budget_data["utilizationPct"], 5.0)


if __name__ == "__main__":
    unittest.main()

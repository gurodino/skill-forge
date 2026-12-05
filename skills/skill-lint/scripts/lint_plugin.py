#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Skill Forge — Strict Google Antigravity Plugin & Skill Specification Linter.

Validates plugin.json against the v1 schema, verifies Marketplace branding rules,
checks SKILL.md frontmatter/bounds/negative-triggers, inspects rules/ glob syntax,
checks hooks.json path rules, and verifies 0755 executable permissions on scripts/.
"""

from __future__ import annotations

import argparse
import json
import re
import stat
import sys
from pathlib import Path
from typing import Any

ALLOWED_MANIFEST_KEYS = {
    "$schema", "name", "displayName", "description", "version", "disabled",
    "logo", "suggestedPrompts", "skills", "author", "homepage",
    "repository", "license", "keywords", "extensions",
}
KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FORBIDDEN_PREFIXES = ("antigravity", "gemini", "claude", "cursor")


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    if not raw.startswith("---\n"):
        return {}, raw
    parts = raw.split("\n---\n", 1)
    if len(parts) != 2:
        return {}, raw
    meta: dict[str, str] = {}
    cur_k: str | None = None
    buf: list[str] = []
    for ln in parts[0][4:].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", ln)
        if m and not ln.startswith("  "):
            if cur_k:
                meta[cur_k] = " ".join(buf).strip()
            cur_k = m.group(1)
            v = m.group(2).strip().strip("'\"")
            buf = [] if v in (">", ">-", "|", "|-") else [v]
        elif cur_k and ln.strip():
            buf.append(ln.strip())
    if cur_k:
        meta[cur_k] = " ".join(buf).strip()
    return meta, parts[1]


def lint_target(root: Path) -> dict[str, Any]:
    root = root.resolve()
    findings: list[dict[str, str]] = []

    def add(sev: str, file_rel: str, msg: str) -> None:
        findings.append({"severity": sev, "file": file_rel, "message": msg})

    manifest_path = root / ".antigravity-plugin" / "plugin.json"
    if not manifest_path.is_file():
        manifest_path = root / "plugin.json"

    if manifest_path.is_file():
        rel_m = str(manifest_path.relative_to(root))
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            extra = set(data.keys()) - ALLOWED_MANIFEST_KEYS
            if extra:
                add("error", rel_m, f"Unsupported manifest properties: {sorted(extra)}")
            name = data.get("name", "")
            if not name or not KEBAB_RE.match(name):
                add("error", rel_m, "Field 'name' is required and must be lowercase kebab-case.")
            for pref in FORBIDDEN_PREFIXES:
                if name.startswith(pref):
                    add("warning", rel_m, f"Plugin name '{name}' must not start with '{pref}'.")
            disp = data.get("displayName", "")
            if disp:
                for pref in FORBIDDEN_PREFIXES:
                    if disp.lower().startswith(pref):
                        add("warning", rel_m, f"displayName '{disp}' must not start with '{pref.title()}'.")
                if disp.lower().endswith((" plugin", " mcp")):
                    add("warning", rel_m, f"displayName '{disp}' should omit 'Plugin' or 'MCP' suffixes.")
            prompts = data.get("suggestedPrompts", [])
            if isinstance(prompts, list) and len(prompts) > 3:
                add("error", rel_m, f"suggestedPrompts allows at most 3 items (found {len(prompts)}).")
            logo = data.get("logo")
            if logo and not (root / logo).is_file():
                add("warning", rel_m, f"Logo file '{logo}' does not exist.")
        except Exception as exc:
            add("error", rel_m, f"Invalid JSON in manifest: {exc}")

    # Lint skills in skills/ and .agents/skills/
    for s_base in (root / "skills", root / ".agents" / "skills"):
        if not s_base.is_dir():
            continue
        for folder in sorted(p for p in s_base.iterdir() if p.is_dir()):
            s_md = folder / "SKILL.md"
            rel_s = str(s_md.relative_to(root)) if s_md.exists() else str(folder.relative_to(root))
            if not s_md.is_file():
                add("error", rel_s, "Skill directory is missing required SKILL.md.")
                continue
            raw = s_md.read_text(encoding="utf-8", errors="ignore")
            meta, body = parse_frontmatter(raw)
            if not meta:
                add("error", rel_s, "SKILL.md is missing valid YAML frontmatter (---).")
                continue
            fm_name = meta.get("name", folder.name)
            if fm_name != folder.name:
                add("error", rel_s, f"Frontmatter name '{fm_name}' does not match folder '{folder.name}'.")
            desc = meta.get("description", "")
            if not desc:
                add("error", rel_s, "Frontmatter 'description' is required.")
            elif len(desc) > 1024:
                add("warning", rel_s, f"Description is {len(desc)} chars (recommended <= 1024).")
            elif "don't use" not in desc.lower() and "do not trigger" not in desc.lower():
                add("note", rel_s, "Consider adding a 'Don't use for...' negative trigger to prevent over-triggering.")

            body_bytes = len(body.encode("utf-8"))
            if body_bytes > 24_000:
                add("warning", rel_s, f"SKILL.md body is {body_bytes} bytes (>24,000 byte preload truncation ceiling).")
            if len(raw.splitlines()) > 500:
                add("note", rel_s, f"SKILL.md has {len(raw.splitlines())} lines (recommended <= 500 lines).")

            scripts_dir = folder / "scripts"
            if scripts_dir.is_dir():
                for sc in sorted(scripts_dir.iterdir()):
                    if sc.is_file() and sc.suffix in (".py", ".sh", ".mjs", ".js"):
                        if not bool(sc.stat().st_mode & stat.S_IXUSR):
                            add("warning", str(sc.relative_to(root)), "Helper script is not executable (chmod 0755 required).")

    # Lint rules/ glob array pitfall
    rules_dir = root / "rules"
    if rules_dir.is_dir():
        for rf in sorted(rules_dir.glob("*.md")):
            if rf.name in ("AGENTS.md", "GEMINI.md"):
                continue
            raw = rf.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^globs:\s*\n\s*-", raw, re.MULTILINE) or re.search(r"^globs:\s*\[", raw, re.MULTILINE):
                add("error", str(rf.relative_to(root)), "Rule 'globs' must be a comma-separated string, not a YAML array.")

    # Lint hooks.json ${PLUGIN_ROOT} pitfall
    hooks_path = root / "hooks.json"
    if hooks_path.is_file():
        htxt = hooks_path.read_text(encoding="utf-8", errors="ignore")
        if "${PLUGIN_ROOT}" in htxt:
            add("warning", "hooks.json", "Use relative script paths (./scripts/...) in hooks.json instead of ${PLUGIN_ROOT}.")

    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    notes = sum(1 for f in findings if f["severity"] == "note")

    return {
        "target": str(root),
        "passed": errors == 0,
        "passedStrict": errors == 0 and warnings == 0,
        "counts": {"errors": errors, "warnings": warnings, "notes": notes},
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill Forge: Validate Antigravity plugin & skill specifications.")
    parser.add_argument("target", nargs="?", default=".", help="Plugin or workspace directory")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args()

    report = lint_target(Path(args.target))
    print(json.dumps(report, indent=2))
    if report["counts"]["errors"] > 0:
        return 1
    if args.strict and report["counts"]["warnings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Skill Forge — Best-Practice Antigravity Skill & Black-Box Script Scaffolder."""

from __future__ import annotations

import argparse
import json
import re
import stat
import sys
from pathlib import Path


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:64] or "new-skill"


def scaffold(base_dir: Path, name: str, description: str, with_script: bool = True) -> dict[str, str]:
    slug = slugify(name)
    skill_dir = base_dir.resolve() / slug
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "references").mkdir(exist_ok=True)

    clean_desc = description.strip().rstrip(".") + "."
    if "don't use" not in clean_desc.lower():
        clean_desc += " Don't use for unrelated workflows outside this domain."

    script_step = (
        f"1. Run `python3 <skill-dir>/scripts/run_{slug.replace('-', '_')}.py --help` as a black box.\n"
        if with_script
        else "1. Inspect target files and validate preconditions.\n"
    )
    skill_md = (
        f"---\nname: {slug}\ndescription: >-\n  {clean_desc}\nlicense: Apache-2.0\n---\n\n"
        f"# {slug.replace('-', ' ').title()}\n\n"
        f"## Workflow\n\n{script_step}"
        f"2. Consult `references/guide.md` only when handling edge cases.\n"
        f"3. Verify outputs with deterministic checks before reporting completion.\n"
    )
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    (skill_dir / "references" / "guide.md").write_text(
        f"# {slug.replace('-', ' ').title()} — Reference Guide\n\nAdd domain tables, schemas, and edge-case rules here.\n",
        encoding="utf-8",
    )

    created_script = ""
    if with_script:
        sc_dir = skill_dir / "scripts"
        sc_dir.mkdir(exist_ok=True)
        sc_file = sc_dir / f"run_{slug.replace('-', '_')}.py"
        sc_file.write_text(
            "#!/usr/bin/env python3\n"
            "import argparse\nimport json\n\n"
            "def main() -> int:\n"
            f'    parser = argparse.ArgumentParser(description="{slug} helper script")\n'
            '    parser.add_argument("target", nargs="?", default=".")\n'
            "    args = parser.parse_args()\n"
            '    print(json.dumps({"status": "ok", "target": args.target}, indent=2))\n'
            "    return 0\n\n"
            'if __name__ == "__main__":\n    raise SystemExit(main())\n',
            encoding="utf-8",
        )
        sc_file.chmod(sc_file.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        created_script = str(sc_file)

    return {"skillName": slug, "skillDir": str(skill_dir), "script": created_script}


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill Forge: Scaffold a compliant Antigravity skill.")
    parser.add_argument("name", help="Skill kebab-case name")
    parser.add_argument("--dir", default=".agents/skills", help="Parent skills directory (default: .agents/skills)")
    parser.add_argument("--description", default="Automates domain tasks with deterministic verification.", help="Skill trigger description")
    parser.add_argument("--no-script", action="store_true", help="Omit starter Python script")
    args = parser.parse_args()

    res = scaffold(Path(args.dir), args.name, args.description, with_script=not args.no_script)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

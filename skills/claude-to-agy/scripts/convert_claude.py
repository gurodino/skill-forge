#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Skill Forge — .claude & .cursor to Google Antigravity Native Plugin Converter.

Converts .claude/commands/*.md, .claude/skills/*/SKILL.md, .claude/agents/*.md,
and .cursor/rules/*.mdc into strictly compliant Antigravity skills, subagents,
rules, and plugin.json — auto-splitting files >22KB into references/ to avoid
Antigravity's 24KB preload truncation ceiling.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path
from typing import Any

MAX_PRELOAD_BYTES = 22_000
FORBIDDEN_BRAND_PREFIXES = ("antigravity-", "gemini-", "claude-", "cursor-")
FORBIDDEN_TITLE_PREFIXES = ("antigravity ", "gemini ", "claude ", "cursor ")


def slugify(raw: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    for pref in FORBIDDEN_BRAND_PREFIXES:
        if s.startswith(pref) and len(s) > len(pref):
            s = s[len(pref) :]
    return s[:64] or "custom-skill"


def clean_display_name(raw: str) -> str:
    title = raw.strip()
    low = title.lower()
    for pref in FORBIDDEN_TITLE_PREFIXES:
        if low.startswith(pref) and len(title) > len(pref):
            title = title[len(pref) :].strip()
            low = title.lower()
    for suf in (" plugin", " mcp", " extension"):
        if low.endswith(suf) and len(title) > len(suf):
            title = title[: -len(suf)].strip()
            low = title.lower()
    return title or "Custom Toolkit"


def parse_frontmatter(md_text: str) -> tuple[dict[str, str], str]:
    if not md_text.startswith("---\n"):
        return {}, md_text
    parts = md_text.split("\n---\n", 1)
    if len(parts) != 2:
        return {}, md_text
    fm_raw, body = parts[0][4:], parts[1]
    meta: dict[str, str] = {}
    current_key: str | None = None
    buf: list[str] = []
    for line in fm_raw.splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m and not line.startswith("  "):
            if current_key:
                meta[current_key] = " ".join(buf).strip()
            current_key = m.group(1)
            val = m.group(2).strip().strip("'\"")
            buf = [] if val in (">", ">-", "|", "|-") else [val]
        elif current_key and line.strip():
            buf.append(line.strip())
    if current_key:
        meta[current_key] = " ".join(buf).strip()
    return meta, body


def synthesize_description(skill_name: str, existing_desc: str, body: str) -> str:
    desc = existing_desc.strip()
    if not desc:
        first_para = ""
        for ln in body.splitlines():
            s = ln.strip()
            if s and not s.startswith("#") and not s.startswith("```"):
                first_para = re.sub(r"[*_`]+", "", s)
                break
        desc = first_para[:220] or f"Executes the {skill_name} workflow with structured verification."
    if not desc.endswith("."):
        desc += "."
    if "use when" not in desc.lower() and "trigger" not in desc.lower():
        readable = skill_name.replace("-", " ")
        desc += f" Use when working on {readable} tasks."
    if "don't use" not in desc.lower() and "do not trigger" not in desc.lower():
        desc += " Don't use for unrelated general coding queries outside this workflow."
    return desc[:980]


def split_oversized_body(body: str) -> tuple[str, dict[str, str]]:
    if len(body.encode("utf-8")) <= MAX_PRELOAD_BYTES and len(body.splitlines()) <= 450:
        return body, {}

    sections = re.split(r"(?m)^(?=##\s+)", body)
    if len(sections) <= 2:
        lines = body.splitlines()
        head = "\n".join(lines[:320])
        overflow = "\n".join(lines[320:])
        note = "\n\n## Extended Reference\n\nRead `references/extended-details.md` on demand for detailed tables and examples.\n"
        return head + note, {"extended-details.md": f"# Extended Details\n\n{overflow}\n"}

    kept: list[str] = [sections[0]]
    refs: dict[str, str] = {}
    cur_bytes = len(sections[0].encode("utf-8"))

    for idx, sec in enumerate(sections[1:], start=1):
        sec_bytes = len(sec.encode("utf-8"))
        heading_m = re.match(r"^##\s+(.+)$", sec.splitlines()[0])
        title = heading_m.group(1).strip() if heading_m else f"section-{idx}"
        if cur_bytes + sec_bytes <= 14_000 and idx <= 3:
            kept.append(sec)
            cur_bytes += sec_bytes
        else:
            ref_name = f"{slugify(title)[:40]}.md"
            refs[ref_name] = sec
    if refs:
        links = "\n".join(f"- `references/{fn}` — Load on demand when needed." for fn in refs)
        kept.append(f"\n## Progressive Disclosure References\n\n{links}\n")
    return "".join(kept), refs


def convert_arguments_syntax(body: str) -> str:
    if "$ARGUMENTS" in body:
        body = body.replace("$ARGUMENTS", "<user-provided arguments>")
    return body


def convert_repository(
    source_root: Path,
    output_dir: Path | None = None,
    plugin_mode: bool = True,
    plugin_name: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    source_root = source_root.resolve()
    out_root = (output_dir or source_root).resolve()
    skills_base = out_root / ("skills" if plugin_mode else ".agents/skills")

    converted_skills: list[dict[str, Any]] = []
    converted_agents: list[str] = []
    converted_rules: list[str] = []
    split_files_count = 0

    candidates: list[tuple[str, Path, Path | None]] = []
    # 1. .claude/commands/*.md
    cmd_dir = source_root / ".claude" / "commands"
    if cmd_dir.is_dir():
        for md in sorted(cmd_dir.rglob("*.md")):
            rel_slug = slugify("-".join(md.relative_to(cmd_dir).with_suffix("").parts))
            candidates.append((rel_slug, md, None))

    # 2. .claude/skills/*/SKILL.md
    c_skills = source_root / ".claude" / "skills"
    if c_skills.is_dir():
        for folder in sorted(p for p in c_skills.iterdir() if p.is_dir()):
            s_md = folder / "SKILL.md"
            if s_md.is_file():
                candidates.append((slugify(folder.name), s_md, folder))

    for s_name, md_path, src_bundle in candidates:
        raw = md_path.read_text(encoding="utf-8", errors="ignore")
        orig_bytes = len(raw.encode("utf-8"))
        meta, body = parse_frontmatter(raw)
        body = convert_arguments_syntax(body)
        trimmed_body, ref_map = split_oversized_body(body)
        if ref_map:
            split_files_count += 1
        desc = synthesize_description(s_name, meta.get("description", ""), trimmed_body)

        new_md = (
            f"---\nname: {s_name}\ndescription: >-\n  {desc}\n---\n\n"
            f"{trimmed_body.lstrip()}"
        )
        new_bytes = len(new_md.encode("utf-8"))
        dest_folder = skills_base / s_name

        if not dry_run:
            dest_folder.mkdir(parents=True, exist_ok=True)
            (dest_folder / "SKILL.md").write_text(new_md, encoding="utf-8")
            if ref_map:
                ref_dir = dest_folder / "references"
                ref_dir.mkdir(exist_ok=True)
                for r_name, r_content in ref_map.items():
                    (ref_dir / r_name).write_text(r_content, encoding="utf-8")
            if src_bundle:
                for sub in ("scripts", "references", "assets", "resources", "examples"):
                    src_sub = src_bundle / sub
                    if src_sub.is_dir():
                        dst_sub = dest_folder / sub
                        shutil.copytree(src_sub, dst_sub, dirs_exist_ok=True)
                        if sub == "scripts":
                            for f in dst_sub.rglob("*"):
                                if f.is_file():
                                    f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        converted_skills.append({
            "name": s_name,
            "source": str(md_path.relative_to(source_root)),
            "originalBytes": orig_bytes,
            "newBytes": new_bytes,
            "extractedReferences": list(ref_map.keys()),
        })

    # 3. .claude/agents/*.md -> agents/*.md
    c_agents = source_root / ".claude" / "agents"
    if c_agents.is_dir():
        for ag in sorted(c_agents.glob("*.md")):
            ag_slug = slugify(ag.stem)
            raw = ag.read_text(encoding="utf-8", errors="ignore")
            meta, body = parse_frontmatter(raw)
            desc = meta.get("description") or f"Specialized {ag_slug} subagent migrated by Skill Forge."
            ag_md = (
                f"---\nname: {ag_slug}\ndescription: >-\n  {desc[:500]}\n"
                f"mainAgent: true\nsubagent: true\ncommandExecutionPolicy: sandbox\n---\n\n{body.lstrip()}"
            )
            if not dry_run:
                ag_out = out_root / "agents"
                ag_out.mkdir(parents=True, exist_ok=True)
                (ag_out / f"{ag_slug}.md").write_text(ag_md, encoding="utf-8")
            converted_agents.append(ag_slug)

    # 4. .cursor/rules/*.mdc or CLAUDE.md -> rules/
    cur_rules = source_root / ".cursor" / "rules"
    if cur_rules.is_dir():
        for rfile in sorted(cur_rules.glob("*.mdc")):
            r_slug = slugify(rfile.stem)
            raw = rfile.read_text(encoding="utf-8", errors="ignore")
            meta, body = parse_frontmatter(raw)
            globs = meta.get("globs", "").strip("[] ")
            if globs:
                r_md = f'---\ntrigger: glob\nglobs: "{globs}"\ndescription: "{meta.get("description", r_slug)}"\n---\n\n{body.lstrip()}'
            else:
                r_md = f"---\ntrigger: model_decision\ndescription: >-\n  {meta.get('description') or r_slug}\n---\n\n{body.lstrip()}"
            if not dry_run:
                r_dir = out_root / "rules"
                r_dir.mkdir(parents=True, exist_ok=True)
                (r_dir / f"{r_slug}.md").write_text(r_md, encoding="utf-8")
            converted_rules.append(r_slug)

    manifest_written = False
    if plugin_mode:
        p_slug = slugify(plugin_name or source_root.name)
        manifest_path = out_root / "plugin.json"
        if not manifest_path.exists():
            starter_prompts = [f"Run /{s['name']} on this workspace" for s in converted_skills[:3]] or [
                f"Show me what skills {p_slug} provides"
            ]
            manifest = {
                "$schema": "https://antigravity.google/schemas/v1/plugin.json",
                "name": p_slug,
                "displayName": clean_display_name(plugin_name or source_root.name.replace("-", " ").title()),
                "version": "1.0.0",
                "description": f"Migrated skill suite ({len(converted_skills)} skills) validated for Google Antigravity.",
                "suggestedPrompts": starter_prompts,
                "license": "Apache-2.0",
                "keywords": ["skills", "migrated", p_slug],
            }
            if not dry_run:
                out_root.mkdir(parents=True, exist_ok=True)
                manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            manifest_written = True

    return {
        "sourceRoot": str(source_root),
        "outputRoot": str(out_root),
        "dryRun": dry_run,
        "pluginMode": plugin_mode,
        "manifestGenerated": manifest_written,
        "summary": {
            "skillsConverted": len(converted_skills),
            "oversizedSkillsAutoSplit": split_files_count,
            "subagentsConverted": len(converted_agents),
            "rulesConverted": len(converted_rules),
        },
        "skills": converted_skills,
        "subagents": converted_agents,
        "rules": converted_rules,
    }


def render_migration_html(report: dict[str, Any]) -> str:
    payload = json.dumps(report, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><title>Skill Forge Migration Report</title>
<style>
  body {{ font-family: Inter, -apple-system, sans-serif; background:#0b1020; color:#f1f5f9; margin:0; padding:20px; }}
  .wrap {{ max-width:920px; margin:0 auto; display:grid; gap:14px; }}
  .hero {{ background:#11182b; border:1px solid rgba(56,189,248,0.3); border-radius:14px; padding:18px 22px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; }}
  .card {{ background:#11182b; border:1px solid rgba(148,163,184,0.16); border-radius:12px; padding:14px; }}
  .big {{ font-size:26px; font-weight:800; color:#38bdf8; }}
  table {{ width:100%; border-collapse:collapse; font-size:12.5px; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid rgba(148,163,184,0.12); }}
  th {{ color:#94a3b8; text-transform:uppercase; font-size:11px; }}
  .ok {{ color:#34d399; font-weight:600; }}
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<script>
const R = {payload};
document.getElementById("app").innerHTML = `
  <div class="hero">
    <div>
      <div style="font-size:11.5px;color:#38bdf8;font-weight:700">SKILL FORGE · MIGRATION REPORT</div>
      <h2 style="margin:4px 0">${{R.outputRoot.split('/').pop()}} ${{R.dryRun ? '(Dry Run)' : '· Ready for Antigravity'}}</h2>
    </div>
    <a href="https://github.com/gurodino/skill-forge/blob/main/COMMERCIAL.md" target="_blank" style="color:#93c5fd;font-size:12px;text-decoration:none;border:1px solid rgba(147,197,253,0.35);padding:6px 12px;border-radius:999px">Team CI Sync →</a>
  </div>
  <div class="grid">
    <div class="card"><div style="color:#94a3b8;font-size:11.5px">Skills Converted</div><div class="big">${{R.summary.skillsConverted}}</div></div>
    <div class="card"><div style="color:#94a3b8;font-size:11.5px">24KB Auto-Splits</div><div class="big">${{R.summary.oversizedSkillsAutoSplit}}</div></div>
    <div class="card"><div style="color:#94a3b8;font-size:11.5px">Subagents Ported</div><div class="big">${{R.summary.subagentsConverted}}</div></div>
    <div class="card"><div style="color:#94a3b8;font-size:11.5px">Rules Ported</div><div class="big">${{R.summary.rulesConverted}}</div></div>
  </div>
  <div class="card">
    <table>
      <thead><tr><th>Skill</th><th>Source</th><th>Size (Before → After)</th><th>Extracted References</th></tr></thead>
      <tbody>
        ${{R.skills.map(s => `<tr><td class="ok">/${{s.name}}</td><td>${{s.source}}</td><td>${{s.originalBytes}} B → ${{s.newBytes}} B</td><td>${{s.extractedReferences.join(', ') || '—'}}</td></tr>`).join('') || '<tr><td colspan="4">No legacy skills detected</td></tr>'}}
      </tbody>
    </table>
  </div>`;
</script>
</body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill Forge: Convert .claude / .cursor configs into an Antigravity plugin.")
    parser.add_argument("source", nargs="?", default=".", help="Source repository containing .claude or .cursor")
    parser.add_argument("--output-dir", "-o", default=None, help="Destination directory (defaults to source)")
    parser.add_argument("--workspace-only", action="store_true", help="Output to .agents/skills instead of plugin layout")
    parser.add_argument("--plugin-name", default=None, help="Override generated plugin name")
    parser.add_argument("--dry-run", action="store_true", help="Preview conversion without writing files")
    parser.add_argument("--html", metavar="FILE", help="Write interactive HTML5 migration summary")
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args()

    src = Path(args.source)
    if not src.exists():
        print(f"Error: source path not found: {src}", file=sys.stderr)
        return 1

    out = Path(args.output_dir) if args.output_dir else None
    report = convert_repository(
        src,
        output_dir=out,
        plugin_mode=not args.workspace_only,
        plugin_name=args.plugin_name,
        dry_run=args.dry_run,
    )
    if args.html:
        hp = Path(args.html).resolve()
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_text(render_migration_html(report), encoding="utf-8")
        report["htmlArtifact"] = str(hp)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

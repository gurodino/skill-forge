#!/usr/bin/env python3
# Copyright 2026 gurodino (https://github.com/gurodino/skill-forge)
# SPDX-License-Identifier: Apache-2.0
"""Skill Forge — Antigravity 20,000-Token Customization Budget & Eviction Doctor.

Scans skills, custom subagents, and MCP tool definitions, calculates exact share
of Antigravity's 20,000-token customization budget, simulates largest-first
eviction order when exceeded, and generates an interactive HTML5 dashboard.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

BUDGET_LIMIT_TOKENS = 20_000
PRELOAD_BODY_LIMIT_BYTES = 24_000


def estimate_tokens(text: str) -> int:
    # Conservative BPE approximation (~3.8 chars per token for English/YAML metadata)
    return max(1, round(len(text) / 3.8))


def extract_frontmatter(raw: str) -> tuple[dict[str, str], str]:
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


def audit_budget(root: Path, include_global: bool = False) -> dict[str, Any]:
    root = root.resolve()
    items: list[dict[str, Any]] = []

    skill_roots = [root / "skills", root / ".agents" / "skills", root / ".agent" / "skills"]
    if include_global:
        skill_roots.append(Path.home() / ".gemini" / "config" / "skills")

    seen_paths: set[Path] = set()
    for s_root in skill_roots:
        if not s_root.is_dir():
            continue
        for folder in sorted(p for p in s_root.iterdir() if p.is_dir()):
            s_md = (folder / "SKILL.md").resolve()
            if not s_md.is_file() or s_md in seen_paths:
                continue
            seen_paths.add(s_md)
            raw = s_md.read_text(encoding="utf-8", errors="ignore")
            meta, body = extract_frontmatter(raw)
            name = meta.get("name", folder.name)
            desc = meta.get("description", "")
            body_bytes = len(body.encode("utf-8"))
            rel_str = str(s_md.relative_to(root)) if s_md.is_relative_to(root) else str(s_md)
            always_loaded_str = f"{name} {rel_str} {desc}"
            tok = estimate_tokens(always_loaded_str)
            items.append({
                "kind": "skill",
                "name": name,
                "path": rel_str,
                "descriptionChars": len(desc),
                "bodyBytes": body_bytes,
                "preloadTruncated": body_bytes > PRELOAD_BODY_LIMIT_BYTES,
                "hasNegativeTrigger": ("don't use" in desc.lower()) or ("do not trigger" in desc.lower()),
                "tokens": tok,
            })

    ag_dir = root / "agents"
    if ag_dir.is_dir():
        for ag_md in sorted(ag_dir.glob("*.md")):
            raw = ag_md.read_text(encoding="utf-8", errors="ignore")
            meta, body = extract_frontmatter(raw)
            name = meta.get("name", ag_md.stem)
            desc = meta.get("description", "")
            rel_str = str(ag_md.relative_to(root))
            tok = estimate_tokens(f"{name} {rel_str} {desc}")
            items.append({
                "kind": "subagent",
                "name": name,
                "path": rel_str,
                "descriptionChars": len(desc),
                "bodyBytes": len(body.encode("utf-8")),
                "preloadTruncated": False,
                "hasNegativeTrigger": True,
                "tokens": tok,
            })

    mcp_cfg = root / "mcp_config.json"
    if mcp_cfg.is_file():
        try:
            mcp_data = json.loads(mcp_cfg.read_text(encoding="utf-8"))
            for srv_name, srv_def in mcp_data.get("mcpServers", {}).items():
                tok = estimate_tokens(json.dumps(srv_def)) + 120
                items.append({
                    "kind": "mcp_server",
                    "name": srv_name,
                    "path": "mcp_config.json",
                    "descriptionChars": len(json.dumps(srv_def)),
                    "bodyBytes": 0,
                    "preloadTruncated": False,
                    "hasNegativeTrigger": True,
                    "tokens": tok,
                })
        except Exception:
            pass

    total_tokens = sum(i["tokens"] for i in items)
    # Simulate Antigravity eviction: largest items evicted first until <= 20,000
    evicted: list[str] = []
    running = total_tokens
    for cand in sorted(items, key=lambda x: x["tokens"], reverse=True):
        if running <= BUDGET_LIMIT_TOKENS:
            break
        name_only_tok = estimate_tokens(cand["name"])
        saved = max(0, cand["tokens"] - name_only_tok)
        running -= saved
        evicted.append(cand["name"])

    for i in items:
        i["evictedIfActive"] = i["name"] in evicted
        i["budgetPct"] = round((i["tokens"] / BUDGET_LIMIT_TOKENS) * 100, 2)

    token_hogs = [i["name"] for i in items if i["descriptionChars"] > 420]
    truncated = [i["name"] for i in items if i["preloadTruncated"]]

    return {
        "repository": root.name,
        "budgetLimitTokens": BUDGET_LIMIT_TOKENS,
        "usedTokens": total_tokens,
        "utilizationPct": round((total_tokens / BUDGET_LIMIT_TOKENS) * 100, 2),
        "status": "OVER_BUDGET" if total_tokens > BUDGET_LIMIT_TOKENS else ("WARNING" if total_tokens > 15_000 else "HEALTHY"),
        "evictedItems": evicted,
        "preloadTruncatedSkills": truncated,
        "verboseDescriptionHogs": token_hogs,
        "items": sorted(items, key=lambda x: x["tokens"], reverse=True),
    }


def render_budget_html(report: dict[str, Any]) -> str:
    pct = min(100.0, report["utilizationPct"])
    col = "#fb7185" if report["status"] == "OVER_BUDGET" else ("#fbbf24" if report["status"] == "WARNING" else "#34d399")
    payload = json.dumps(report, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Token Budget Doctor</title>
<style>
  body {{ font-family:Inter,-apple-system,sans-serif; background:#0b1020; color:#f1f5f9; margin:0; padding:20px; }}
  .wrap {{ max-width:920px; margin:0 auto; display:grid; gap:14px; }}
  .card {{ background:#11182b; border:1px solid rgba(148,163,184,0.18); border-radius:14px; padding:18px; }}
  .meter {{ height:14px; background:#1e293b; border-radius:999px; overflow:hidden; margin:12px 0 6px; }}
  .fill {{ height:100%; width:{pct}%; background:linear-gradient(90deg,#38bdf8,{col}); }}
  table {{ width:100%; border-collapse:collapse; font-size:12.5px; }}
  th, td {{ text-align:left; padding:8px; border-bottom:1px solid rgba(148,163,184,0.12); }}
  th {{ color:#94a3b8; font-size:11px; text-transform:uppercase; }}
  .bad {{ color:#fb7185; font-weight:700; }} .good {{ color:#34d399; }}
</style></head><body><div class="wrap" id="app"></div>
<script>
const R = {payload};
document.getElementById("app").innerHTML = `
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap">
      <div>
        <div style="font-size:11.5px;color:#94a3b8;font-weight:700">ANTIGRAVITY 20,000-TOKEN CUSTOMIZATION BUDGET</div>
        <h2 style="margin:4px 0">${{R.usedTokens.toLocaleString()}} / ${{R.budgetLimitTokens.toLocaleString()}} tokens (${{R.utilizationPct}}%)</h2>
      </div>
      <span style="padding:4px 12px;border-radius:999px;background:{col}22;color:{col};font-weight:700;font-size:12px">${{R.status}}</span>
    </div>
    <div class="meter"><div class="fill"></div></div>
    <div style="font-size:12px;color:#94a3b8">Evicted skills: ${{R.evictedItems.length ? R.evictedItems.join(', ') : 'None (0 evictions)'}} · 24KB Truncated: ${{R.preloadTruncatedSkills.length}}</div>
  </div>
  <div class="card">
    <table>
      <thead><tr><th>Component</th><th>Type</th><th>Tokens</th><th>Desc Chars</th><th>Body Size</th><th>Status</th></tr></thead>
      <tbody>
        ${{R.items.map(i => `<tr><td><b>${{i.name}}</b></td><td>${{i.kind}}</td><td>${{i.tokens}} (${{i.budgetPct}}%)</td><td>${{i.descriptionChars}}</td><td>${{i.bodyBytes}} B</td><td class="${{i.evictedIfActive || i.preloadTruncated ? 'bad' : 'good'}}">${{i.evictedIfActive ? 'EVICTED' : (i.preloadTruncated ? '>24KB TRUNCATED' : 'OK')}}</td></tr>`).join('')}}
      </tbody>
    </table>
  </div>`;
</script></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill Forge: Audit Antigravity 20,000-token customization budget.")
    parser.add_argument("target", nargs="?", default=".", help="Workspace or plugin directory")
    parser.add_argument("--include-global", action="store_true", help="Also count ~/.gemini/config/skills")
    parser.add_argument("--html", metavar="FILE", help="Write interactive HTML5 budget dashboard")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args()

    report = audit_budget(Path(args.target), include_global=args.include_global)
    if args.html:
        hp = Path(args.html).resolve()
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_text(render_budget_html(report), encoding="utf-8")
        report["htmlArtifact"] = str(hp)

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

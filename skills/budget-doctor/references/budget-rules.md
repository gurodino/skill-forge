# Antigravity Customization Token Budget Rules

Load this reference when explaining eviction behavior or optimizing large skill collections.

## Runtime Thresholds

- **Shared Customization Budget (`20,000` tokens):** Shared across all active skills (`name` + `path` + `description`), custom subagents, workflows, and MCP tool definitions. (Separate from the `20,000`-token rules budget.)
- **Eviction Policy (Largest First):** When total customization metadata exceeds `20,000` tokens, Antigravity evicts the **largest** items first, degrading evicted skills to name-only entries without descriptions (so autonomous model invocation stops triggering them).
- **Preloaded Body Ceiling (`24,000` bytes):** Inline preloaded `SKILL.md` bodies are truncated at `24,000` bytes from the bottom after YAML frontmatter.
- **Per-Read File Ceiling (`800` lines / `46,080` bytes):** Keep `SKILL.md` under `500` lines so a single on-demand read captures the complete protocol.

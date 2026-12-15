# Context-file size limits (official docs)

Checked 2026-12-15. "Hard" = enforced (cut off, skipped or warned); "advice" = the vendor's recommendation. Re-check the URLs before changing a budget.

## Claude Code

Source: https://code.claude.com/docs/en/memory
- CLAUDE.md, advice: "target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence."
- CLAUDE.md, hard (warning only): startup warning at 40,000 characters per file with a 200K context window; nothing is cut off.
- Rules and subdirectory CLAUDE.md that load on demand (path-scoped rules), hard: over a per-file size limit, Claude receives only the start of the file.
- Files over 4 MiB are skipped.
- `@path` imports help organisation but don't reduce context.
- Auto memory, hard: only the first 200 lines or 25 KB of MEMORY.md load at session start.

Source: https://code.claude.com/docs/en/skills
- SKILL.md, advice: "Keep SKILL.md under 500 lines. Move detailed reference material to separate files."
- Hard: description + when_to_use are cut at 1,536 characters in the skill listing.
- Hard: after a summary, each re-attached skill keeps its first 5,000 tokens; all re-attached skills share 25,000 tokens.

Source: https://code.claude.com/docs/en/sub-agents
- Agent name, hard: at most 256 characters; longer, starting with `-`, or containing `:` → the file is skipped.
- Descriptions, advice: keep them short; startup warning when all custom agents' descriptions together exceed 15,000 tokens. Put detail in the agent's prompt instead.
- No length guidance for the agent prompt itself.

## Codex

Source: https://learn.chatgpt.com/docs/agent-configuration/agents-md (developers.openai.com/codex/guides/agents-md redirects here)
- AGENTS.md, hard: Codex reads the global file (~/.codex/AGENTS.override.md or AGENTS.md) and one file per directory from the project root down to the working directory, and stops adding files once their combined size reaches `project_doc_max_bytes` (default 32 KiB). The rest is cut off.
- Raise it in ~/.codex/config.toml (the docs' example: `project_doc_max_bytes = 65536`) or split instructions across nested directories.
- No include/import syntax; no recommended line count.
- Not stated in the docs: whether the global file counts toward the 32 KiB (likely, since the limit is "combined"), and whether Codex warns when it cuts.

Source: https://learn.chatgpt.com/docs/agent-configuration/rules
- Codex "rules" (~/.codex/rules/*.rules) are command-execution policy in Starlark (`prefix_rule(pattern=..., decision="allow"|"prompt"|"forbidden")`), not prose instructions. Prose rules must go in AGENTS.md.

Source: https://learn.chatgpt.com/docs/agent-configuration/subagents
- Custom agents: ~/.codex/agents/*.toml with name, description, developer_instructions. The docs don't say whether they also get the global AGENTS.md.

Skills (no official Codex page found; the skills page returned 404):
- OpenAI's skill-creator (https://github.com/openai/skills/blob/main/skills/.system/skill-creator/SKILL.md) advises a SKILL.md body under 500 lines.
- Unofficial: https://github.com/openai/codex/issues/13941 reports skill descriptions over 1,024 characters are rejected.

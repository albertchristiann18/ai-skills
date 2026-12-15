---
paths:
  - "**/CLAUDE.md"
  - "**/AGENTS.md"
  - "**/.claude/**"
  - "**/SKILL.md"
  - "**/ai-skills/**"
---

# Context-file size budgets

When creating or editing a Claude context file (any `CLAUDE.md`, or anything under a `.claude/` folder, incl. `~/.claude/` and the ai-skills repo):

- `CLAUDE.md` — **under 200 lines.** Longer files cost context every session and reduce adherence. If it grows: facts → path-scoped `rules/`, procedures → `skills/`.
- `AGENTS.md` (Codex) — every `AGENTS.md` loaded in one session, global and project, shares **32 KiB** (`project_doc_max_bytes`); past it Codex cuts the rest off. Check `wc -c` after each change to the generated `~/.codex/AGENTS.md`.
- Any `SKILL.md` — **under 500 lines.**
- `rules/*.md` — one topic per file; path-scope with `paths:` frontmatter whenever the rule only applies to one repo.
- Agent prompts (`agents/prompts/*.md`) — every line must change the agent's behavior; if removing a line wouldn't cause mistakes, remove it. Exception: lines encoding real past incidents stay.

Sources and the full list of hard limits: `<ai-skills>/references/context-file-limits.md`.

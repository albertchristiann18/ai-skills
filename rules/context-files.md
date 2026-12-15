---
paths:
  - "**/CLAUDE.md"
  - "**/.claude/**"
  - "**/SKILL.md"
  - "**/ai-skills/**"
---

# Context-file size budgets

When creating or editing a Claude context file (any `CLAUDE.md`, or anything under a `.claude/` folder, incl. `~/.claude/` and the ai-skills repo):

- `CLAUDE.md` — **under 200 lines.** Longer files cost context every session and reduce adherence. If it grows: facts → path-scoped `rules/`, procedures → `skills/`.
- Any `SKILL.md` — **under 500 lines.**
- `rules/*.md` — one topic per file; path-scope with `paths:` frontmatter whenever the rule only applies to one repo.
- Agent files (`agents/claude/*.md`) — every line must change the agent's behavior; if removing a line wouldn't cause mistakes, remove it. Exception: lines encoding real past incidents stay.

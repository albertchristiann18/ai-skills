---
paths:
  - ".claude/**"
---

# Context-file size budgets (.claude/ maintenance)

When creating or editing any file under `.claude/`:

- `CLAUDE.md` — **under 200 lines.** Longer files consume context every session and reduce instruction adherence. If it grows: move facts into path-scoped `rules/`, procedures into `skills/`.
- Any `SKILL.md` — **under 500 lines.**
- `rules/*.md` — one topic per file; path-scope with `paths:` frontmatter whenever the rule only applies to one repo.
- Agent files (`agents/*.md`) — every line must change the agent's behavior; if removing a line wouldn't cause mistakes, remove it. Exception: lines encoding real past incidents (migration corruption, false executor reports) stay.

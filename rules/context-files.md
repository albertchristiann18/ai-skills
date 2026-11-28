# Context-file size budgets

When creating or editing a Claude context file (any `CLAUDE.md`, or anything under a `.claude/` folder, including `~/.claude/` and the ai-skills repo):

- `CLAUDE.md` — **under 200 lines.** Longer files consume context every session and reduce instruction adherence. If it grows: move facts into path-scoped `rules/`, procedures into `skills/`.
- Any `SKILL.md` — **under 500 lines.**
- `rules/*.md` — one topic per file; path-scope with `paths:` frontmatter whenever the rule only applies to one repo.
- Agent files (`agents/*.md`) — every line must change the agent's behavior; if removing a line wouldn't cause mistakes, remove it. Exception: lines encoding real past incidents stay.

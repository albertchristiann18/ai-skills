# Toolchain setup (reference — not loaded into context)

Everything Claude Code needs is recorded machine-readably in this folder; a fresh clone only needs the commands below where noted.

## Plugins — auto-restored, no action needed

Declared in `settings.json` → `enabledPlugins`; Claude Code prompts to install them on first launch in this project:

| Plugin | Purpose | Originally installed with |
|---|---|---|
| `pyright-lsp@claude-plugins-official` | Live Python type diagnostics for the `backend` agent | `claude plugin install pyright-lsp@claude-plugins-official --scope project` |
| `typescript-lsp@claude-plugins-official` | Live TS diagnostics for the `frontend` agent | `claude plugin install typescript-lsp@claude-plugins-official --scope project` |
| `frontend-design@claude-plugins-official` | Design-quality guidance for UI-building specs | `claude plugin install frontend-design@claude-plugins-official --scope project` |

## Skills — two layers (global-wins-on-clash)

**Global layer** — the full Matt Pocock catalog in `~/.claude/skills/` (symlinked from `~/.agents/skills/`), shared by every repo. **Not committed here.**
- Install: `npx skills add mattpocock/skills -g`
- Update: `npx skills update -g`
- Global lock: `~/.agents/.skill-lock.json` (CLI-owned)

**ai-skills layer** — `deliver`, `deliver-tickets`, `deliver-tdd`, `deliver-review`, `deliver-build`, `shadcn`, `interface-design` live in the ai-skills repo's `skills/` and are symlinked into `~/.claude/skills/` (see the repo `README.md`). The `deliver-*` skills replace the former mini-erp forks (`to-tickets-mini-erp`, `tdd-mini-erp`, `code-review-mini-erp`, `orchestrate-ticket`); the `deliver-` prefix keeps Matt's same-named globals from shadowing them. No project-local skills.

## External runtime dependencies (not managed by Claude Code)

- Backend: Python 3.12 + `uv`, PostgreSQL 15 in Docker on port 5433
- Frontend: Node + `npm`
- `gh` CLI for GitHub operations

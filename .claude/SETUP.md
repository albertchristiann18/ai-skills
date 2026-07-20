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

**Local layer** — this repo's 6 customs in `skills/` (committed, travel with the repo). Because a same-named global skill **overrides** a project one, the three mini-erp forks carry a `-mini-erp` suffix so they stay reachable:
- `to-tickets-mini-erp/`, `code-review-mini-erp/`, `tdd-mini-erp/` — forked from mattpocock for the mini-erp two-repo workflow (tracked in the repo-root `skills-lock.json`)
- `orchestrate-ticket/` — hand-written single-repo ticket build loop (executor → `/code-review-mini-erp` → sub-repo commit + gitlink bump); local-only, no global twin
- `shadcn/` — official shadcn/ui skill (originally `npx skills add shadcn/ui`); **not** in the mattpocock global catalog, so kept local
- `interface-design/` — dashboard/admin UI craft (originally from ui-skills.com, `dammyjay93/interface-design`); local-only

## External runtime dependencies (not managed by Claude Code)

- Backend: Python 3.12 + `uv`, PostgreSQL 15 in Docker on port 5433
- Frontend: Node + `npm`
- `gh` CLI for GitHub operations

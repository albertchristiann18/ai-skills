# CLAUDE.md — mini-erp workspace

This is the **outer workspace** holding two sub-repos that are developed together:

- `mini-erp-backend/` — Django 5.2 + DRF, PostgreSQL, `uv`. A small ERP: catalog, inventory (FIFO COGS), purchasing, sales + returns, finance AP/AR, Shopee/TikTok omnichannel sync.
- `mini-erp-frontend/` — React 19 + Vite + TS, Tailwind v4, TanStack Query, `npm`.

They are **nested git repos** tracked as gitlinks by the outer repo (no `.gitmodules`). Conventions, structure, commands, and test standards live in `.claude/rules/backend.md` and `.claude/rules/frontend.md`.

Work runs from **this outer folder**, where both repos are visible at once — never from inside one sub-repo. A feature is one vertical slice through both.

---

## Primary workflow — `/deliver`

Run from this outer folder so one pass sees both repos. **Full step-by-step: `.claude/GUIDELINE.md`.**

`/deliver <Feature>` is the single entry point: plan (`/wayfinder`) → spec → **you approve the spec** → per-repo tickets → build one ticket per fresh session (`implementer`, test-first via `deliver-tdd`, mandatory `deliver-review` gate) → commit. It proposes **small** (same session, straight through) or **big** (one decision/ticket per session; `/clear`, then `/deliver <Feature>` again) and resumes purely from files. Skill: `~/.claude/skills/deliver/SKILL.md`.

- Spec **pins the API contract** (endpoint + request/response shape) both repos build against.
- **One ticket = one repo** (`**Repo:** backend | frontend`); a feature needing both becomes linked tickets (frontend `Blocked by:` backend).
- After the sub-repo commit, `deliver-build` bumps the outer gitlink and updates `PRODUCT.md` (see Commit rules).

Other entry points: `/triage` for incoming bug reports / requests you didn't create; `/diagnosing-bugs` for hard or intermittent bugs; `/improve-codebase-architecture` for upkeep; `deliver-review <fixed-point>` to review any diff standalone. `/qa` files issues conversationally.

---

## Agent skills

### Skills layer

Skills load from `~/.claude/skills/`: the global Matt Pocock catalog (install `npx skills add mattpocock/skills -g`, refresh `npx skills update -g`) plus the ai-skills customs symlinked from `skills/` (`deliver`, `deliver-*`, `interface-design`, `shadcn`). No project-local skills.

### Issue tracker

`/deliver` records: decisions (wayfinder map + tickets) in the vault `~/personal/information/Deliver/<Feature>/`; spec + tickets in `docs/deliver/<slug>/`. `PRODUCT.md` stays the build-status history; root `tickets.md` and `scratch/` hold pre-`/deliver` history. See `docs/agents/issue-tracker.md`.

### Triage labels

Five canonical roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded on each issue file's `Status:` line — defaults, unremapped. See `docs/agents/triage-labels.md`.

### Domain docs

Multi-context: `CONTEXT-MAP.md` at the workspace root points to `mini-erp-backend/CONTEXT.md` and `mini-erp-frontend/CONTEXT.md`. Read both before a cross-cutting slice. See `docs/agents/domain.md`.

---

## Stack & commands

- **Backend** `mini-erp-backend/` (Django 5.2 + DRF, PostgreSQL, `uv`): tests `uv run pytest` · types `uv run mypy --config-file mypy.ini` · lint `uv run ruff check && uv run ruff format --check`. Never `python manage.py test`; never call pip/python directly. Full detail in `.claude/rules/backend.md`.
- **Frontend** `mini-erp-frontend/` (React 19 + Vite + TS, `npm`): gate `npm run test && npm run type-check && npm run lint`. Full detail in `.claude/rules/frontend.md`.

## Hard rules

- Tests first (red → green → refactor). **No commit while any test is red.**
- New migrations only — **never edit an applied migration** (see `backend.md`; this has corrupted state before).
- Money / quantity fields: `Decimal`, never `float`.
- No new dependencies without flagging it explicitly.
- Shell & git conventions — **see `.claude/rules/shell-and-git.md`.** In short: avoid `cd`; use directory flags — `uv run --directory <repo> …` for Python, `git -C <repo> <read>` for git (a PreToolUse hook auto-approves read-only git). Never `cd repo && git …` (git-hooks gate) or subshell `( … )` (prompts). Push/commit/add prompt; `reset --hard`/`clean`/`rebase`/`branch -D`/`rm`/`filter-branch` hard-blocked.
- Business logic lives in `services.py` / `selectors.py` (backend) and hooks (frontend) — not in views, templates, models, or components.

## Commit rules

See `.claude/rules/commit.md`. In short: sole-authored by Albert Christian, **no attribution trailers**. A vertical slice usually produces changes in both sub-repos — commit inside each sub-repo first, then record the gitlink bump(s) in the outer repo. Never leave a half-committed slice.

---

## Optional helpers (not mandatory gates)

The `.claude/agents/` roster — `backend`, `frontend`, and `Explore` — is available for ad-hoc delegation. `/deliver` builds through the global `implementer` agent and reviews through the `deliver-review` skill, not these.

`PRODUCT.md` holds the product vision and build-status history.

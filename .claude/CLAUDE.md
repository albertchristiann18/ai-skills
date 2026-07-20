# CLAUDE.md — mini-erp workspace

This is the **outer workspace** holding two sub-repos that are developed together:

- `mini-erp-backend/` — Django 5.2 + DRF, PostgreSQL, `uv`. A small ERP: catalog, inventory (FIFO COGS), purchasing, sales + returns, finance AP/AR, Shopee/TikTok omnichannel sync.
- `mini-erp-frontend/` — React 19 + Vite + TS, Tailwind v4, TanStack Query, `npm`.

They are **nested git repos** tracked as gitlinks by the outer repo (no `.gitmodules`). Conventions, structure, commands, and test standards live in `.claude/rules/backend.md` and `.claude/rules/frontend.md`.

Work runs from **this outer folder**, where both repos are visible at once — never from inside one sub-repo. A feature is one vertical slice through both.

---

## Primary workflow — the engineering flow (Matt Pocock skills)

You drive the build directly (no delegated-router layer). Run the whole flow from this folder so one pass builds both repos. **Full step-by-step with commands: `.claude/GUIDELINE.md`.**

1. **`/wayfinder`** — chart a large, foggy effort as a map of investigation tickets; resolve them until the way is clear. For a small, already-clear idea, start at `/grill-with-docs` (or `/grill-me`) instead.
2. **`/to-spec`** — turn the sharpened thread into one spec spanning both repos. The spec **pins the API contract** (endpoint + request/response shape) that backend and frontend both build against.
3. **`/to-tickets-mini-erp`** — break the spec into **per-repo** tracer-bullet slices. **One ticket targets exactly one repo** (`backend` *or* `frontend`); a feature needing both becomes linked tickets sharing the contract (frontend `Blocked by:` backend). The complete path runs through that one repo's layers.
4. **`/orchestrate-ticket <id>`** — orchestrated build of one single-repo ticket: the repo's executor (test-first via `/tdd-mini-erp`) → auto-runs `/code-review-mini-erp` (Standards + Spec, a mandatory gate — you don't type it) → commit the sub-repo → bump the outer gitlink. **One ticket = one repo = one fresh session; clear context between tickets.** (Use `/implement` instead for a hands-on direct build.)

**Context hygiene:** keep grilling → spec → tickets in one unbroken window; start each `/implement` fresh. Use `/handoff` to carry context to a new session when a thread fills up; `/compact` only at clean phase breaks.

Other entry points: `/triage` for incoming bug reports / requests you didn't create; `/diagnosing-bugs` for hard or intermittent bugs; `/improve-codebase-architecture` for upkeep; `/code-review-mini-erp <fixed-point>` to review any diff standalone (it also runs automatically inside `/orchestrate-ticket`). `/qa` files issues conversationally.

---

## Agent skills

### Skills layer

Skills load from two layers, **global-wins-on-clash**: the **global Matt Pocock catalog** in `~/.claude/skills/`, shared by every repo (install `npx skills add mattpocock/skills -g`, refresh `npx skills update -g` — not committed here), plus this repo's **local customs** in `.claude/skills/`. Because a same-named global skill overrides a project one, the three mini-erp forks carry a `-mini-erp` suffix to stay reachable: `to-tickets-mini-erp`, `code-review-mini-erp`, `tdd-mini-erp`. Local-only customs keep their name: `orchestrate-ticket`, `interface-design`, `shadcn`. Everything else (`/wayfinder`, `/to-spec`, `/implement`, `/grill-with-docs`, …) resolves from the global layer.

### Issue tracker

Project trackers `PRODUCT.md` and `tickets.md` at the **workspace root**; PRDs and wayfinder maps under `scratch/<feature>/`. One home for both sub-repos; no external PR surface. See `docs/agents/issue-tracker.md`.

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

The `.claude/agents/` roster — `backend` and `frontend` (the executors `/orchestrate-ticket` delegates to) and `Explore` (ad-hoc "where is X" search) — is available for delegation. Review runs through the `/code-review-mini-erp` skill (two parallel Standards/Spec sub-agents), not a standing agent. The engineering flow above does **not** require you to invoke the executors by hand — `/orchestrate-ticket`, `/implement`, and `/tdd-mini-erp` drive them.

`PRODUCT.md` holds the product vision and build-status history.

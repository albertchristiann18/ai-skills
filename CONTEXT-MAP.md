# Context Map

This is a **multi-context** workspace. Each context below is its own bounded domain with its own glossary. Read the `CONTEXT.md` for whichever layer(s) you're about to touch — a vertical-slice feature usually touches both.

| Context  | Root                 | CONTEXT.md                    | Domain                                                                                     |
| -------- | -------------------- | ----------------------------- | ------------------------------------------------------------------------------------------ |
| backend  | `mini-erp-backend/`  | `mini-erp-backend/CONTEXT.md`  | Django 5.2 + DRF, PostgreSQL. Catalog, inventory (FIFO COGS), purchasing, sales + returns, finance AP/AR, Shopee/TikTok omnichannel sync. |
| frontend | `mini-erp-frontend/` | `mini-erp-frontend/CONTEXT.md` | React 19 + Vite + TS, Tailwind v4, TanStack Query. Routes, components, query keys, UI vocabulary. |

## How skills use this

- `/grill-with-docs`, `/domain-modeling`, `/diagnosing-bugs`, `/tdd`, `/improve-codebase-architecture` read the relevant `CONTEXT.md` before working.
- Workspace-wide architectural decisions go in `docs/adr/` at this root; context-specific ones go in `mini-erp-backend/docs/adr/` or `mini-erp-frontend/docs/adr/`.
- Agent config (issue tracker, triage labels, domain-consumer rules) lives in `docs/agents/`.

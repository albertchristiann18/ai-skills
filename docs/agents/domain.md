# Domain Docs

How the engineering skills should consume this workspace's domain documentation when exploring the codebase.

This is a **multi-context** workspace: two sub-repos, each its own bounded context with its own domain language.

## Before exploring, read these

- **`CONTEXT-MAP.md`** at the workspace root — it points at one `CONTEXT.md` per context. Read each one relevant to the layer you're about to work in.
- **`mini-erp-backend/CONTEXT.md`** — Django/DRF domain language (catalog, inventory + FIFO COGS, purchasing, sales + returns, finance AP/AR, Shopee/TikTok sync).
- **`mini-erp-frontend/CONTEXT.md`** — React/TanStack Query domain language (routes, components, query keys, UI vocabulary).
- **`docs/adr/`** at a context's root — read ADRs that touch the area you're about to work in.

A vertical-slice ticket usually touches **both** repos, so read **both** `CONTEXT.md` files before implementing it.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) grows them lazily as terms and decisions get resolved.

## File structure

```
mini-erp-project/                 ← outer workspace root
├── CONTEXT-MAP.md                ← the map: which CONTEXT.md is where
├── docs/adr/                     ← workspace-wide decisions (if any)
├── mini-erp-backend/             ← context: backend
│   ├── CONTEXT.md
│   └── docs/adr/                 ← backend-specific decisions
└── mini-erp-frontend/            ← context: frontend
    ├── CONTEXT.md
    └── docs/adr/                 ← frontend-specific decisions
```

## Use the glossary's vocabulary

When your output names a domain concept (in a ticket title, a refactor proposal, a hypothesis, a test name), use the term as defined in the relevant `CONTEXT.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal — either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders) — but worth reopening because…_

---
paths:
  - "mini-erp-backend/**"
  - "mini-erp-frontend/**"
---

# Code reuse (applies to backend and frontend)

Before writing any new function, component, hook, or utility: **search for an existing one first** (Grep/Glob). Extend or parameterize what exists instead of duplicating.

- Two functions sharing 3+ lines of logic → extract a shared helper.
- A new function where an existing one could take a parameter → extend the existing one.
- Repo-specific reuse patterns live in `.claude/rules/backend.md` and `.claude/rules/frontend.md`.

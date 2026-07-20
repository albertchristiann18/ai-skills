---
paths:
  - "mini-erp-frontend/**"
---

# Frontend structure & conventions (mini-erp-frontend/)

React 19 · Vite · TypeScript · Tailwind v4 + Shadcn · TanStack Query v5 · Zustand · React Hook Form + Zod · Vitest + RTL + MSW · **npm**

## Commands

**Invocation:** run from the workspace root and append `--prefix mini-erp-frontend` to each `npm run` below — never `cd` in. See `shell-and-git.md` (the single source of truth for sub-repo command access).

```bash
npm run test && npm run type-check && npm run lint   # validation gate before every commit
npm run dev     # or: build
```

## Architecture

`Page (route wrapper, pages/<domain>/) → colocated page-level component (also pages/<domain>/) → hook → api/<domain>.ts → backend`

`features/<domain>/` is retired (FE3) — domain-specific components/modals/forms colocate directly
inside `pages/<domain>/` next to the pages that use them. `components/` holds nothing
domain-specific anymore.

**Hard rule:** components never call `api/` directly — always through a hook.

## Placement rules

| What | Where |
|---|---|
| Domain component/modal/form | `pages/<domain>/` — colocated next to the pages that use it; never `components/modals/`, `features/`, or root |
| Hook/type used by ONE domain (non-API) | `hooks/<domain>/` (e.g. `useSourcingPool.ts`) |
| Hook/type used by 2+ domains | `hooks/` / `types/` |
| API-calling hooks | `hooks/api/use<Domain>.ts`; simple CRUD → `createCrudHooks` factory, hand-write only for `staleTime`/custom keys/multi-key invalidation |
| Shared, non-domain component | `components/ui/` (Shadcn primitives) or `components/layout/` (app shell) only |
| Display atoms (StatusBadge, Currency, DateDisplay, FormField) | `components/ui/` — use them, never format inline |
| Tests | `pages/<domain>/__tests__/` — never colocated `.test.tsx`, never at root |

Note: `pages/<domain>/` folders now mix routed pages with non-routed helper components — "is
this a route?" is answered by checking `App.tsx`, not the folder alone.

## Component rules

- No `any`, ever; `import type` for type-only imports; explicit prop interfaces
- Under ~200 lines; complex state → custom hook; JSX pattern repeated 3+ times → file-local helper component (`Cell`, `Row`, `FormField`) in the same file
- Semantic HTML (`<button>` not `<div onClick>`; every input has a label)
- Every async operation shows all three states: loading, actionable error, explicit empty
- Forms: React Hook Form + Zod, schema mirrors backend validation, submit disabled while in flight
- Tailwind tokens + `cn()` — never hardcoded hex/px; no `console.log` in committed code

## Tests

- Cover: happy path, error state (API failure shows right message), edge cases, key user interactions
- Names describe user scenarios: `test('disables submit button while request is in flight')`, not `test('renders correctly')`
- Mock hooks at module level (`vi.mock`), match real return interfaces (no `any`); MSW for integration only

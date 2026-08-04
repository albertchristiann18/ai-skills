---
paths:
  - "mini-erp-frontend/**"
---

# Frontend structure & conventions (mini-erp-frontend/)

React 19 · Vite · TypeScript · Tailwind v4 + Shadcn · TanStack Query v5 · React Hook Form + Zod · Vitest + RTL + MSW · **npm**

_(Zustand is **not** adopted and not installed — see the state ladder below.)_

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
| API-calling hooks | `hooks/api/use<Domain>.ts` (inventory: `hooks/api/inventory/` — split by resource, with an `index.ts` barrel — the one domain grouped as a subfolder instead of a flat file); simple CRUD → `createCrudHooks` factory, hand-write only for `staleTime`/custom keys/multi-key invalidation |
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

## Layered boundaries (ESLint-enforced)

Three physical tiers, enforced by `eslint-plugin-boundaries` in `eslint.config.js`:

- **app** — `App.tsx` / `main.tsx` (entry + router); may import anything.
- **domain** — `pages/<domain>/`; may import shared + its own folder.
- **shared** — `components/{ui,layout}`, `hooks/`, `hooks/api/`, `api/`, `types/`, `lib/`, `constants/`, `contexts/`, `test/`.

**Ratchet complete (#21 — final lock):** every domain under `pages/` — inventory, auth, finance,
profile, dashboard, marketplace, sales, purchasing — is sealed to error. There is no domain left at
warn; the per-domain warn→error scaffolding stays in `eslint.config.js` only as a forward-looking
safety net for shared-tier `max-lines` and any future 9th domain, not because any current domain
still needs it.

**Sealing a domain is one line.** `eslint.config.js` derives all eight seal blocks from a single
`SEALED_DOMAINS` table via `sealDomain()` — a 9th domain is a new `{ domain, files }` entry, not a
copied block. Add the domain's files there (the list is explicit because type-first encodes domain
identity in *filenames* outside `pages/`, so no glob can infer it). ⚠️ Flat-config blocks sharing a
rule name **replace** rather than merge, so the seal blocks must stay last in the array — this is
what silently turned the global `domain↛api` warn into dead code between #9 and #20.

| Rule | Meaning | Severity |
|---|---|---|
| cross-domain page ban | a `pages/<domain>/` folder may not import a **sibling** domain page folder | **error** (0 violations, locked in) |
| `shared↛pages` | shared tier may never import a page | **error** (0 violations, locked in — #9) |
| `pages↛api` | a page may not import `api/` directly — data access via hooks only | **error for all 8 domains** (inventory, auth, finance, profile, dashboard, marketplace, sales, purchasing — each domain's `pages/<domain>/**`, `hooks/<domain>/**`, `api/<domain>.ts`, `types/<domain>.ts`; inventory also `hooks/api/inventory/**`; finance also `lib/financeKeys.ts`; marketplace also `lib/marketplaceKeys.ts`; sales also `hooks/sales/**` and `lib/salesKeys.ts`; purchasing also `hooks/purchasing/**` and `lib/purchasingKeys.ts`) |
| `max-lines` | responsibility-count proxy | warn at 200 for shared-tier files; **error at 300 for all 8 domains'** production files (same scope as above, `__tests__` excluded) — zero files over 300 lines under `pages/` |

`api`/`types`/`hooks-api` are the sanctioned shared **data** surface — domains couple through typed data, not each other's components.

## Data & async conventions

- **Error type:** `ApiError = { status, message, fieldErrors?, code? }` (`lib/errors.ts`). `normalizeError()` maps every DRF shape (`detail`, field-dict, `non_field_errors`, network/timeout→`status: 0`) to it, wired into the axios response interceptor in `api/client.ts` — every hook's `error` is `ApiError`.
- **Typed `http` wrapper** (`lib/http.ts`): api functions use `http.get/post/patch/delete<T>()` and return `Promise<T>` — no per-hook `.then(r => r.data)`.
- **Query-key factory** (`lib/queryKeys.ts`): `createQueryKeys(resource)` → `{ all, lists, list(filters), details, detail(id) }`, the single source of truth for keys **and** invalidation; threaded into `createCrudHooks`. Always invalidate via the factory.
- **`staleTime`:** global default **60s**. Override per-domain: **volatile** (stock, dashboard aggregates → 0/short); **reference** (categories, warehouses, suppliers → 5min).
- **Three-state primitives** (`components/ui/queryPrimitives.tsx`): `Loading` / `ErrorState` (takes an `ApiError`, shows message + retry) / `Empty`, plus a **`QueryState`** wrapper consuming a query result. Every async surface shows all three states — use `QueryState` for a full query result, the atoms for custom layouts.

## Forms & state

- **Forms:** React Hook Form + Zod is the single pattern. Client Zod schemas are **UX validation, not source of truth** — the backend serializer stays authoritative; `ApiError.fieldErrors` reconciles server rejections onto fields.
- **Helpers** (`lib/formHelpers.ts`): `applyApiErrors(form, error)` (field errors → `setError`, rest → toast; the standard mutation `onError`) and `useResetOnOpen(form, open, values)` (removes the duplicated reset effect).
- **State ladder (Zustand NOT adopted; no `stores/`):** (1) server → TanStack Query; (2) local ephemeral → `useState`/`useReducer`; (3) URL-belonging (filters, pagination, tab, selected id) → URL search params; (4) app-wide rarely-changing → React Context (auth + theme).

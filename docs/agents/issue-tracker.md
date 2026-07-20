# Issue tracker: Local Markdown (outer workspace)

Issues, PRDs, and wayfinder maps for **both** sub-repos live as markdown in this outer workspace — the project trackers `PRODUCT.md` and `tickets.md` at the **workspace root**, and PRDs / wayfinder maps under `scratch/` — **not** inside `mini-erp-backend/` or `mini-erp-frontend/`.

## Why the outer folder

A single feature is a **vertical slice** that cuts through both repos (Django migration + serializer + endpoint **and** the React form + query). Its spec and tickets therefore need one home where both repos are visible. Splitting issues into the two sub-repos would re-create the "manage it twice" problem the vertical-slice model exists to avoid.

## Conventions

- One feature per directory: `scratch/<feature-slug>/`
- The PRD is `scratch/<feature-slug>/PRD.md` — it **pins the API contract** (endpoint + request/response shape) that backend and frontend both build against
- The full ticket set for a feature is `tickets.md` (or `scratch/<feature-slug>/tickets.md` if you prefer to scope it) — all tickets in dependency order, blockers first, each with a `Blocked by:` line naming the titles it depends on
- **One ticket = one repo.** Each ticket targets exactly `backend` or `frontend`, declared on a `**Repo:**` line. A feature needing both becomes linked tickets (frontend `Blocked by:` backend) that share the spec's API contract, so neither side is ever built with the other in context. `/to-tickets` does the splitting; `/orchestrate-ticket` consumes one ticket = one repo per session.
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `scratch/<feature-slug>/` (creating the directory if needed), or append the ticket to `tickets.md`.

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the ticket title directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `scratch/<effort>/map.md` — the Notes / Decisions-so-far / Fog body.
- **Child ticket**: `scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.

## PRs as a request surface

Not applicable — local markdown has no pull requests. Incoming work is filed as markdown by hand or via `/qa`.

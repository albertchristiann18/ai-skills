# How to use the skills — end-to-end guide

The mini-erp workspace holds two sub-repos (`mini-erp-backend/` Django, `mini-erp-frontend/` React) developed together. This guide is the **step-by-step for a feature, start to finish**, with the exact commands you type. The one-line version lives in `CLAUDE.md`; this is the long form.

**Core principle:** *you* are the planner and decision-maker. The planning phase is where every design choice is made — by you. Agents are executors: they implement tickets you approved, and never decide architecture, domain rules, or scope.

Run **everything from this outer folder** (`mini-erp-project/`), never from inside a sub-repo.

---

## The shape in one picture

```
PLAN (human-led, one session)              BUILD (orchestrated, one session per ticket)
────────────────────────────────          ───────────────────────────────────────────
/wayfinder        (big/foggy only)
     │
/grill-with-docs  ── you answer ──▶ CONTEXT.md + docs/adr/
     │
/to-spec          ──▶ scratch/<feature>/PRD.md   (BOTH repos + API contract)
     │
/to-tickets-mini-erp       ──▶ tickets.md                 (PER-REPO tickets)
     │                                        │
     └──────────── /clear ───────────────────┘
                                              ▼
                          /orchestrate-ticket <id>   ← one ticket = one repo = one session
                              executor → /code-review-mini-erp → commit sub-repo → bump gitlink
                              /clear, then the next ticket
```

**The golden rule:** the **spec spans both repos** (that's where backend and frontend agree on the API contract). Each **ticket is one repo**. Each **`/orchestrate-ticket` run builds one ticket in one fresh session.**

---

## Phase 0 — Setup (already done, once per project)

Nothing to do. For the record: skills load in **two layers** — the global Matt Pocock catalog in `~/.claude/skills/` (install `npx skills add mattpocock/skills -g`, refresh `npx skills update -g`) plus this repo's local customs in `.claude/skills/`. Because global wins on a name clash, the three mini-erp forks are suffixed `-mini-erp` (`to-tickets-mini-erp`, `code-review-mini-erp`, `tdd-mini-erp`); `orchestrate-ticket`, `interface-design`, `shadcn` are local-only. `/setup-matt-pocock-skills` configured the local-markdown tracker (`docs/agents/`), and the `backend`/`frontend` executors are wired. See `SETUP.md`.

---

## Phase 1 — Planning (human in the loop)

Keep this whole phase in **one session** (grill → spec → tickets). Use a strong model here — bad decisions are the most expensive thing in the flow.

### 1a. (Only for big, foggy efforts) map it first
```
/wayfinder
```
Use this **only** when the work is too big for one session — e.g. mapping a whole module across both repos. It produces an investigation map under `scratch/<effort>/` with child tickets you resolve one per session until the way is clear. **Skip it for a single, already-clear feature** — start at grilling.

### 1b. Grill the design until it's unambiguous
```
/grill-with-docs
```
The agent interrogates **you** until the design has no gaps. Your answers land in `CONTEXT.md` (the domain glossary) and `docs/adr/`. Don't let it assume — you are the decision-maker. (For a quick idea, `/grill-me` is the lighter version.)

### 1c. Turn the sharpened thread into a spec
```
/to-spec
```
Produces `scratch/<feature>/PRD.md` — **one document spanning both repos**. Its most important job: **pin the API contract** (the exact endpoint + request/response JSON) that the backend and frontend will each build against. **Read the spec. Edit anything wrong before continuing** — your approval is the gate.

### 1d. Break the spec into per-repo tickets
```
/to-tickets-mini-erp
```
Cuts the spec into `tickets.md`. **Each ticket targets exactly one repo** (a `**Repo:** backend | frontend` line). A feature needing both becomes **linked tickets** — a backend ticket for the endpoint, then a frontend ticket that consumes it (`Blocked by:` the backend one), both quoting the shared contract. **Read the tickets. Reorder / merge / split as needed.**

Then clear context before building:
```
/clear
```

---

## Phase 2 — Implementation (one ticket per fresh session)

For each ticket, open a **fresh session** and run:
```
/orchestrate-ticket <ticket-id>
```
What happens automatically, all in one repo:
1. Reads the ticket + its repo's `CONTEXT.md` + referenced ADRs; records the sub-repo's HEAD as the fixed point.
2. Delegates to the ticket's executor (`backend` **or** `frontend`) — test-first via `/tdd-mini-erp`.
3. Runs **`/code-review-mini-erp`** (two parallel sub-agents: Standards ← `.claude/rules/<repo>.md` + Fowler smells, and Spec ← the ticket). This is the review gate — no separate reviewer agent.
4. If the review has hard findings → re-runs the executor with them → re-reviews (max 2 loops).
5. Runs the repo's full suite, and only if green: commits **inside the sub-repo**, bumps the outer gitlink, updates `PRODUCT.md`.

Then **you** eyeball the result, and:
```
/clear          # then /orchestrate-ticket <next-id> in a fresh session
```

You can also run the review by hand anytime, against any point:
```
/code-review-mini-erp <fixed-point>
```

---

## Worked example — "record a sales return"

```
# ── planning session ──
/grill-with-docs           # answer questions → CONTEXT.md, ADRs
/to-spec                   # → scratch/sales_return/PRD.md, pins POST /api/sales-returns/ contract
/to-tickets-mini-erp                # → tickets.md:
                           #    T1 [backend]  POST /api/sales-returns/ + service + tests
                           #    T2 [frontend] return form + mutation   (Blocked by: T1)
/clear

# ── build session 1 (backend) ──
/orchestrate-ticket T1     # backend executor → /code-review-mini-erp → commit backend + gitlink bump
/clear

# ── build session 2 (frontend) ──
/orchestrate-ticket T2     # frontend executor → /code-review-mini-erp → commit frontend + gitlink bump
```

Both repos built; each ticket one repo; each session focused.

### Try it first — dry run
A throwaway ticket already exists in `tickets.md` ("Add a healthcheck endpoint"). Run `/orchestrate-ticket "Add a healthcheck endpoint"` once, end-to-end, to see the pipeline work before trusting it with real tickets. Delete that ticket afterward.

---

## Rules of thumb

- **One ticket = one repo = one fresh session.** Never build two tickets, or touch both repos, in one `/orchestrate-ticket` run.
- **`/clear`, don't `/compact`, between tickets** — a clean context beats a summarized one.
- **Read the spec and the tickets.** If you didn't, you delegated the decisions — which defeats the whole point.
- **Vague ticket → garbage code.** If an executor would need to ask questions, the fix is a better ticket (go grill deeper), not an interactive agent — subagents can't reliably stop and ask mid-task.
- **Money-critical logic** (finance summaries, inventory valuation, FIFO COGS): review the diff yourself line-by-line, don't trust the loop blind.
- Keep **grill → spec → tickets in one window**; use `/handoff` to carry context to a fresh session if a thread fills up.

## Other entry points (not the main flow)

- `/triage` — an incoming bug/request you didn't create; sorts it and applies a `Status:` label.
- `/diagnosing-bugs` — a hard or intermittent bug.
- `/qa` — file issues conversationally.
- `/improve-codebase-architecture` — upkeep / refactor planning.

## Where things live

| Thing | Path |
|---|---|
| Feature spec (PRD) + wayfinder maps | `scratch/<feature>/` |
| Ticket set | `tickets.md` |
| Domain glossary (per repo) | `mini-erp-backend/CONTEXT.md`, `mini-erp-frontend/CONTEXT.md` (via `CONTEXT-MAP.md`) |
| Coding standards (auto-load per repo) | `.claude/rules/backend.md`, `.claude/rules/frontend.md` |
| Tracker / triage / domain config | `docs/agents/` |

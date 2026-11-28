# How to build a feature — `/deliver`

The mini-erp workspace holds two sub-repos (`mini-erp-backend/` Django, `mini-erp-frontend/` React) developed together. This is the long form of the `CLAUDE.md` workflow. The skill itself: `~/.claude/skills/deliver/SKILL.md`.

**Core principle:** *you* decide. Planning is where every design choice is made — by you. Agents execute tickets you approved; they never decide architecture, domain rules, or scope.

Run everything from this outer folder, never from inside a sub-repo.

---

## The shape

```
/deliver <Feature>
   │
   ├─ plan      /wayfinder: destination + frontier  ──▶ proposes small | big, you confirm
   │
   ├─ small ──▶ same session: implementer (test-first) → deliver-review → commit → vault note
   │
   └─ big
       ├─ plan     one decision ticket per session        ──▶ vault Deliver/<Feature>/
       ├─ spec     to-spec → YOU APPROVE                  ──▶ docs/deliver/<slug>/spec.md
       ├─ tickets  deliver-tickets (per-repo slices)      ──▶ docs/deliver/<slug>/tickets.md
       └─ build    one ticket per fresh session (deliver-build)
                   implementer → deliver-review → commit sub-repo → bump gitlink → PRODUCT.md
```

Between sessions: `/clear`, then `/deliver <Feature>`. It works out the stage from files; nothing lives only in the chat.

**The golden rule:** the **spec spans both repos** (backend and frontend agree on the API contract there). Each **ticket is one repo**. Each **build session is one ticket**.

---

## Where things live

| Thing | Path |
|---|---|
| Decisions (wayfinder map + decision tickets) | `~/personal/information/Deliver/<Feature>/` |
| Feature topic note (Decisions / Findings / Open / Links) | `~/personal/information/<Feature>.md` |
| Spec + implementation tickets | `docs/deliver/<slug>/` |
| Build-status history | `PRODUCT.md` |
| Pre-`/deliver` history | root `tickets.md`, `scratch/` |
| Domain glossary (per repo) | `mini-erp-backend/CONTEXT.md`, `mini-erp-frontend/CONTEXT.md` (via `CONTEXT-MAP.md`) |
| Coding standards (auto-load per repo) | `.claude/rules/backend.md`, `.claude/rules/frontend.md` |

---

## Worked example — "record a sales return" (big)

```
# session 1 — chart
/deliver Sales Return       # destination + frontier → big → map in vault, decision tickets
/clear
# sessions 2..n — one decision ticket each
/deliver Sales Return
/clear
# spec + tickets session
/deliver Sales Return       # spec pins POST /api/sales-returns/ → you approve → tickets:
                            #   [backend]  POST /api/sales-returns/ + service + tests
                            #   [frontend] return form + mutation   (Blocked by: backend)
/clear
# build sessions — one ticket each
/deliver Sales Return       # backend ticket → review → commit backend + gitlink bump
/clear
/deliver Sales Return       # frontend ticket → review → commit frontend + gitlink bump
```

Review any diff by hand: ask for `deliver-review <fixed-point>`.

---

## Rules of thumb

- **One ticket = one repo = one fresh session.** Never two tickets, or both repos, in one build.
- **`/clear`, don't `/compact`, between sessions** — `/deliver` resumes from files.
- **Read the spec and the tickets.** If you didn't, you delegated the decisions.
- **Vague ticket → garbage code.** If the implementer would need to ask, the fix is a better ticket (decide more in planning), not an interactive agent.
- **Money-critical logic** (finance summaries, inventory valuation, FIFO COGS): review the diff yourself line by line.

## Other entry points

- `/triage` — an incoming bug/request you didn't create.
- `/diagnosing-bugs` — a hard or intermittent bug.
- `/qa` — file issues conversationally.
- `/improve-codebase-architecture` — upkeep / refactor planning.

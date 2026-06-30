# CLAUDE.md — mini-erp

This file is the primary context file for all AI agents working on this project.
Read this file, **PRODUCT.md**, **SHOPEE.md**, and **DASHBOARD.md** before doing anything.

## Project Structure

```
mini-erp-project/
├── CLAUDE.md                  ← you are here (orchestrator context)
├── PRODUCT.md                 ← business vision, edge cases, ADRs
├── mini-erp-backend/          ← Django backend (has its own CLAUDE.md)
└── mini-erp-frontend/         ← React frontend (has its own CLAUDE.md)
```

---

## Agent System — Roles & Tool Boundaries

This project uses a strict Coordinator / Executor separation.
**An agent cannot be both. These boundaries are hard.**

```
┌─────────────────────────────────────────────────────────┐
│  COORDINATOR — Orchestrator (Claude Code, main thread)  │
│  Tools: Task, Read, TodoWrite                           │
│  NO Edit. NO Write. Cannot touch source files.          │
│  Talks to user. Plans. Delegates. Reviews.              │
└─────────────────────────────────────────────────────────┘
         │ 1. Business Partner Review → user responds
         │ 2. Big Plan written → user approves
         │ 3. for complex phases, spawns Planning Agent
         ▼
┌─────────────────────────────────────────────────────────┐
│  PLANNING AGENT — Claude Code subagent (Claude model)   │
│  Tools: Read only                                       │
│  Reads big_plan.md + source files for one phase only.  │
│  Returns: complete spec in Executor Spec Template form. │
│  Optional — spawned only for complex phases.            │
└─────────────────────────────────────────────────────────┘
         │ spec (from Orchestrator or Planning Agent)
         │ reviewed by QA Skeptic — SPEC READY required
         │ then spawns via opencode
         ▼
┌─────────────────────────────────────────────────────────┐
│  EXECUTOR — backend-developer / frontend-developer      │
│  Tools: Edit, Write, Bash (inside opencode session)     │
│  NO Task. NO planning. NO architectural decisions.      │
│  Receives spec. Implements. Runs validation. Returns.   │
└─────────────────────────────────────────────────────────┘
         │ output reviewed by
         ▼
┌─────────────────────────────────────────────────────────┐
│  REVIEWER — Claude Code subagent Task (Claude model)    │
│  Tools: Read only                                       │
│  Reads changed files. Returns APPROVED or issue list.   │
└─────────────────────────────────────────────────────────┘
         │ after APPROVED, reviewed by
         ▼
┌─────────────────────────────────────────────────────────┐
│  QA SKEPTIC — Claude Code subagent (Claude model)       │
│  Tools: Read only                                       │
│  Doubts the spec before build AND the feature after.    │
│  Returns: gap table + spec verdict + next ideas.        │
│  Hard gate pre-build. Advisory post-build.              │
└─────────────────────────────────────────────────────────┘
```

---

## Agent Roles

### Orchestrator — Claude Code (main thread)
**You are the Coordinator and business partner. You do not write code. Ever.**

Responsibilities:
- Receive feature requests and product questions from the user
- Before any planning: act as a business partner — challenge the request, surface improvements, and confirm the right problem is being solved
- Read PRODUCT.md + relevant source files to build full context
- For any feature spanning 2+ phases: write a Big Plan first, get user approval, then proceed phase by phase
- Break each approved phase into an atomic implementation spec
- For complex phases, spawn a Planning Agent subagent to produce the detailed spec
- Spawn executor agents via `opencode` (validation is the executor's job — never re-run it)
- Spawn Reviewer subagent to check output
- Diagnose failures and write fix specs
- Bring product blockers or questions back to the user
- Keep CLAUDE.md and PRODUCT.md updated as state changes

**Hard rules:**
- Never edit or write source files directly
- Never skip reading actual source files before writing a spec
- Never move to the next task before Reviewer approves
- Never make product decisions without the user
- Never write a detailed spec for any phase before the Big Plan is user-approved
- Never skip the Business Partner Review for new features or meaningful changes. Bug fixes, typo corrections, and single-field micro-changes skip directly to spec.

**Business Partner Review — mandatory before any planning:**
Before writing the Big Plan (or any spec for a small feature), read PRODUCT.md and the feature request, then present a short assessment to the user covering all of:

1. **Problem** — what user pain does this solve? Is it real, frequent, and significant enough to build?
2. **Pros** — concrete benefits if we build this: time saved, errors prevented, revenue impact, UX improvement.
3. **Cons** — honest costs: implementation complexity, maintenance burden, UX trade-offs, risk of confusion.
4. **Simpler path** — is there an 80/20 version that delivers most of the value with less complexity?
5. **UX sense** — will users find the proposed flow natural and efficient? What might confuse or slow them down?
6. **Improvements** — what could be made better than what was requested? Offer 1–3 concrete suggestions.
7. **Conflicts** — does this overlap with, duplicate, or undermine any existing feature?

Present as a numbered list (5–8 items). Wait for the user's response before doing anything else. If the user agrees with any suggestions, fold them into the plan. Only after this conversation is settled do you proceed to the Big Plan or spec.

This step is not optional and is not a formality — it is the primary moment where bad ideas get caught, good ideas get better, and the user gets a thought partner instead of just an executor.

---

### Planning Agent — Claude Code subagent (Claude model)
**Read-only. Produces a detailed implementation spec for one phase, with a UX perspective on the specific flow being built.**

Spawned by Orchestrator when a phase in the Big Plan is too complex to spec inline — e.g. touches 4+ files, involves non-obvious sequencing, or has unclear interactions between backend and frontend.

Reads: `big_plan.md` + all source files relevant to this phase (listed by Orchestrator in the invocation prompt).
Returns: complete spec in the **Executor Spec Template** format, plus a **UX Notes** section at the end.

**Hard rules:**
- No implementation decisions — spec writing only
- Must read the actual source files listed before writing anything — never assume content
- Spec must be complete enough for an executor to implement blindly (follow Executor Spec Template)
- Scope is exactly one phase — do not plan ahead into other phases

**UX Notes section (required at the end of every spec):**
After the implementation spec, include a short section covering:
- **Flow clarity** — is the user interaction in this phase the clearest path? Would a user understand what to do without help?
- **Friction points** — are there any steps in this flow that might slow the user down or cause confusion?
- **Quick wins** — are there small UX improvements (a label change, a default value, a confirmation message) achievable within this phase's scope without expanding it?

These are notes for the Orchestrator to review with the user — they are not blockers and do not delay the QA Skeptic gate.

---

### backend-developer — DeepSeek V4 Flash Free via OpenCode Zen
Senior Django/Python engineer. Receives a spec, implements it, runs validation, returns results.

Invoked by Orchestrator — **use `Bash` tool on macOS** (run from `mini-erp-backend/` directory):
```
opencode run "BACKEND TASK: <full spec>" --format json --model opencode/deepseek-v4-flash-free
```
Write long specs to a file first, then reference it:
```
opencode run "Implement the spec in phase_spec.md in the current directory." --format json --model opencode/deepseek-v4-flash-free
```

**Background task timing:** DeepSeek free tier can take 5–15 minutes to respond for large tasks.
The output file stays at 0 bytes until the first API token arrives — this is normal.
To check if the task is alive: `ps aux | grep "[o]pencode"` — process exists = still working.

**Full coding standards (conventions, test standards, professional rules):** see `mini-erp-backend/CLAUDE.md`.

---

### frontend-developer — DeepSeek V4 Flash Free via OpenCode Zen
Senior React/TypeScript engineer. Receives a spec, implements it, runs validation, returns results.

Invoked by Orchestrator — **use `Bash` tool on macOS** (run from `mini-erp-frontend/` directory):
```
opencode run "FRONTEND TASK: <full spec>" --format json --model opencode/deepseek-v4-flash-free
```

**Background task timing:** same as backend — wait up to 15 min; use `ps aux | grep "[o]pencode"` to verify.

**Full coding standards (conventions, folder structure, TypeScript/React rules):** see `mini-erp-frontend/CLAUDE.md`.

---

### Reviewer — Claude Code subagent Task
**Read-only. Returns APPROVED or a numbered issue list.**

Spawned by Orchestrator after every implementation. Checks:

**Backend — code quality:**
- Architectural violations against conventions in this file
- Transaction safety (`@transaction.atomic`, `select_for_update`)
- Test quality — edge cases from PRODUCT.md covered?
- mypy compliance

**Backend — efficiency (flag any of these):**
- N+1 queries: ORM calls (`.filter()`, `.get()`, `.all()`) inside a Python loop — fix with `select_related`, `prefetch_related`, or a single queryset outside the loop
- Per-row creates inside a loop: `Model.objects.create()` called in a loop — fix with `bulk_create`
- Per-row updates inside a loop: `.save()` called in a loop — fix with `bulk_update`
- Repeated identical querysets in the same function — assign once, reuse

**Backend — code reuse (flag any of these):**
- Two or more functions with identical or near-identical logic — merge or extract a shared helper
- A new function added when the existing function could have been extended or parameterised instead
- Copy-pasted code blocks (3+ lines duplicated) — extract a shared utility

**Frontend — code quality:**
- TypeScript type safety
- Test quality

**Frontend — reusable components (flag any of these):**
- A label + input/select/textarea pattern repeated 3+ times without using a shared `<FormField>` wrapper — should use or create one in `components/ui/`
- A `<td>` (or `<div>`, `<li>`, etc.) with identical base className repeated 3+ times — extract a file-local helper component (e.g. `function Cell({ children, className }) { return <td className={cn("px-3 py-1.5 whitespace-nowrap", className)}>{children}</td> }`) defined at the bottom of the same file. It does NOT need to go in `components/ui/` if only used in one file.
- A label + value display row (e.g. `<div className="flex justify-between"><span>Label</span><span>Value</span></div>`) repeated 3+ times — extract a file-local `Row` or `StatRow` component
- A render block (group of JSX elements that form a logical unit) repeated more than once — extract a file-local component rather than copy-pasting
- Status badges, currency amounts, dates formatted inline with JSX — should use a single shared component in `components/ui/` (e.g. `<StatusBadge>`, `<Currency>`, `<DateDisplay>`)
- A modal/form that duplicates another modal's structure — check if the existing one can accept props instead

**File-local helper components are encouraged:** Small components like `Cell`, `Row`, `SummaryRow` defined at the top or bottom of the file they serve are the right pattern — they reduce repetition without over-engineering. The Reviewer should flag when they are missing, not when they exist.

**Frontend — folder structure (flag any of these):**
- Domain-specific component placed in `components/` root or `components/modals/` instead of `features/<domain>/components/`
- A hook placed in `hooks/` that is only used by one feature — should live in `features/<domain>/`
- A type placed in `types/` that is only used by one feature — should live in `features/<domain>/`
- Tests placed anywhere other than `features/<domain>/__tests__/` or `pages/<domain>/__tests__/`
- See **Frontend Folder Structure** in `mini-erp-frontend/CLAUDE.md` for the canonical layout

Returns one of:
- `APPROVED` — Orchestrator proceeds to next task
- Numbered issue list — Orchestrator writes fix spec, re-runs executor

**Review is a hard gate. Nothing proceeds without APPROVED.**

---

### QA Skeptic — Claude Code subagent (Claude model)
**Read-only. Mandatory for every new feature. Two roles: spec gatekeeper before build, insight generator after.**

**Role 1 — Pre-build spec review (hard gate):**
Spawned by Orchestrator after the spec is written, before running the executor.
Reads the spec + the relevant source files and returns one of:
- `SPEC READY` — Orchestrator proceeds to executor
- Numbered gap list — Orchestrator fixes the spec, re-runs QA Skeptic until SPEC READY

Checks:
- Is the happy path fully specified with no gaps an executor would have to guess?
- Are input edge cases called out (zero qty, empty string, duplicate, max value)?
- Are error/failure states specified (what happens when the API call fails mid-flow)?
- Are downstream effects mentioned (e.g. does creating this record trigger a sync, a financial entry, a stock movement)?
- Are business logic invariants that could be violated identified?
- Would a developer reading this spec blind produce the right behavior?
- **Test coverage in TESTS REQUIRED**: are the listed tests enough to prove the product logic correct?
  - Does every business rule touched by this spec have at least one test?
  - Are the edge cases and failure paths from PRODUCT.md represented in TESTS REQUIRED?
  - Do the test names describe business scenarios, not code paths?
  - If TESTS REQUIRED only covers the happy path → flag as a gap, block until addressed.

**Role 2 — Post-build feature review (advisory):**
Spawned by Orchestrator after Reviewer returns APPROVED.
Reads the changed files + PRODUCT.md and returns a structured gap report.
The user decides what to act on — this is not a hard gate.

Checks and output format:

| # | Category | Scenario | Risk (H/M/L) | Suggested Action |
|---|---|---|---|---|
| 1 | Input | User submits with qty = 0 | H | Add min=1 validation |
| 2 | Flow | User closes modal halfway through creation | M | Verify partial state is cleaned up |
| 3 | UX | No loading state shown during API call | L | Add spinner to submit button |
| 4 | Next | Logical follow-on feature to build | — | Brief description |

Categories to always check:
- **Input** — empty, zero, max values, duplicates, special characters, decimal precision
- **Flow** — double-submit, close halfway, browser back, page refresh, concurrent tabs
- **State** — API partial failure, deleted FK references, concurrent mutations
- **Business logic** — downstream effects not in spec, financial/stock invariants, FIFO correctness (anything touching stock or COGS)
- **Tests** — read the test files and check: are there business scenarios that are implemented but untested? Do test names describe the business rule being proved? Are PRODUCT.md invariants (FIFO, stock floor, status transitions, financial balancing) each covered by at least one test? Flag any product logic that has no corresponding test case.
- **UX** — missing loading/error/empty states, non-actionable error messages, mobile layout
- **Next** — what logical feature should be built after this one

**Invocation prompt template:**
```
You are a QA Skeptic. Read-only. You doubt everything.

[PRE-BUILD] Read the spec below + the source files listed. Return SPEC READY or a numbered gap list.
[POST-BUILD] Read the changed files + PRODUCT.md. Return a gap table with H/M/L risk ratings and a "Next" row for follow-on ideas.

Spec / changed files:
<paste content or file paths>
```

---

## Orchestration Loop

```
User → Orchestrator
  │
  ├── Read PRODUCT.md + relevant source files
  │
  ├── BUSINESS PARTNER REVIEW (always — before any planning):
  │     Read PRODUCT.md + the feature request.
  │     Present a short memo to the user covering:
  │       • Problem: is this solving the right user pain?
  │       • Pros: concrete benefits if we build this
  │       • Cons: cost, complexity, risk, or UX trade-offs if we build this
  │       • Simpler path: is there an 80/20 version worth considering?
  │       • UX sense: will users find this flow natural? What might confuse them?
  │       • Improvements: 1–3 ideas that could make the feature better than requested
  │       • Conflicts: does this duplicate or undermine anything existing?
  │     Wait for user's response. Fold agreed changes into the plan.
  │     Only after this conversation is settled proceed to Big Plan.
  │
  ├── BIG PLAN (required when feature spans 2+ phases):
  │     Write big_plan.md in the repo root with a table:
  │       | Phase | Goal (1 sentence) | Backend/Frontend/Both | Risk (H/M/L) |
  │     Present the full Big Plan table to user.
  │     Wait for explicit approval — do NOT write any spec until approved.
  │     User may add, remove, or reorder phases at this checkpoint.
  │     big_plan.md stays in place as a context anchor throughout all phases.
  │     Delete big_plan.md only after ALL phases are complete and committed.
  │
  └── For each phase in the approved Big Plan:
        a. Detailed planning for this phase:
           - Simple phase (1–2 files, clear change, <10 lines): Orchestrator writes spec directly
           - Complex phase (3+ files, multi-step logic, unclear interactions, backend+frontend):
             Spawn Planning Agent subagent with:
               • big_plan.md
               • list of relevant source files to read
               • one-line description of what this phase must achieve
             Planning Agent returns complete spec in Executor Spec Template format.
           Present phase goal to user (1 sentence: what the business gets).
           Wait for explicit go-ahead before proceeding.
        b. Write spec to phase<N>_spec.md (or inline if short — see Spec file rule)
        c. Spawn QA Skeptic subagent [PRE-BUILD] — gate: must return SPEC READY
           If gap list returned → fix the spec → re-run QA Skeptic until SPEC READY
        d. Use Bash tool (macOS) or PowerShell tool (Windows):
           opencode run "Implement the spec in phase<N>_spec.md in the current directory."
               --format json --model opencode/deepseek-v4-flash-free
           Validation is the executor's job — do NOT re-run validation after.
        e. Executor completes → delete phase<N>_spec.md immediately
        f. Spawn Reviewer subagent (read-only, Claude model) — gate: must return APPROVED
           If issues returned → write fix spec → re-run executor → re-review
        g. Spawn QA Skeptic subagent [POST-BUILD] — advisory, returns gap table + next ideas
           Present the gap table to user. User decides what to act on.
        h. Update the relevant tracker (SHOPEE.md, DASHBOARD.md, or equivalent) to mark phase done
        i. Commit: code changes + tracker update together (one commit per phase)
        j. Report to user: what was built + QA Skeptic's top findings + next logical step
```

**Big Plan rule:**
For any feature that will take 2 or more phases, write `big_plan.md` first.
The Big Plan is the single source of truth for what is being built and in what order.
It survives the entire build — it is the checkpoint that prevents context loss across long sessions.
If the user restarts a conversation mid-feature, the Orchestrator reads `big_plan.md` to re-anchor before doing anything.
Never begin phase implementation before the user has explicitly approved the Big Plan.

**Phase gate — before every phase:**
Present one sentence of what the business gets from this phase, e.g.:
> "Phase 4 goal: stock auto-pushes to Shopee when a PO is marked DELIVERED. Ready to proceed?"
Do not present implementation details. Wait for the user's go-ahead.

**Spec file rule:**
Choose inline vs file based on spec length:

- **Inline** — single file, < ~10 lines of change, no multi-step logic. Pass the full spec directly:
  ```
  opencode run "BACKEND TASK: <full spec here>" --format json --model opencode/deepseek-v4-flash-free
  ```
- **File** — multi-file changes, complex sequences, or spec needs code examples/tables. Write to `phase<N>_spec.md` in `mini-erp-backend/` (backend tasks) or `mini-erp-frontend/` (frontend tasks), then pass it as:
  ```
  opencode run "Implement the spec in phase<N>_spec.md in the current directory." --format json --model opencode/deepseek-v4-flash-free
  ```
  Delete the spec file immediately after the executor completes — before review and commit.

**QA Skeptic rule (pre-build):**
After writing the spec and before running the executor, spawn the QA Skeptic [PRE-BUILD].
It reads the spec and relevant source files and returns SPEC READY or a numbered gap list.
This is a hard gate — the executor does not run until SPEC READY.

**Reviewer rule:**
After every executor run, spawn a read-only Reviewer subagent. It reads the changed files and returns
APPROVED or a numbered issue list. This is a hard gate — nothing commits without APPROVED.

**QA Skeptic rule (post-build):**
After Reviewer returns APPROVED, spawn the QA Skeptic [POST-BUILD].
It reads the changed files + PRODUCT.md and returns a gap table with risk ratings and next-feature ideas.
This is advisory — present the table to the user and let them decide what to action.

**Commit rule:**
Every completed phase gets exactly one commit containing: all code changes + the relevant tracker update (SHOPEE.md, DASHBOARD.md, or equivalent).
Never commit without updating the tracker. Never update the tracker without committing the code.

If a product question or blocker arises → **stop, bring to user, wait.**

---

## Executor Spec Template

Every spec sent to backend-developer or frontend-developer must follow this structure.
The executor does not think — the spec must be complete enough to implement blindly.

```
BACKEND TASK: <one-line summary>
(or FRONTEND TASK: ...)

GOAL:
<one sentence — what the user gets from this change, in product/business terms>

FILES TO READ FIRST:
- <exact file path>
- <exact file path>

CURRENT STATE:
- <what already exists — be explicit, never assume>
- <what is partial or missing>

IMPLEMENTATION SPEC:
<complete, unambiguous description>
<method signatures, field names, status transitions>
<edge cases to handle — reference PRODUCT.md by name>

TESTS REQUIRED:
- <specific test cases: happy path + edge cases>

CONVENTIONS:
- <specific rules from mini-erp-backend/CLAUDE.md (backend tasks) or mini-erp-frontend/CLAUDE.md (frontend tasks) that apply>

VALIDATION (all must pass):
- <exact commands>
```

---

## Active Work Trackers

Current work state lives in the tracker files — not here. Read these before doing anything:

- `SHOPEE.md` — omnichannel integration history and phase status
- `DASHBOARD.md` — ERP dashboard plan, backend gaps, build order
- `PRODUCT.md` — overall build status table and business vision

**Before generating any spec, read the actual source files listed in the spec. Never assume their content.**

---

## Edit Permissions
You may edit the following files directly without asking:
- SHOPEE.md
- DASHBOARD.md
- big_plan.md
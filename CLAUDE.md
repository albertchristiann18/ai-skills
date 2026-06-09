# CLAUDE.md — mini-erp

This file is the primary context file for all AI agents working on this project.
Read this file, **PRODUCT.md**, **SHOPEE.md**, and **DASHBOARD.md** before doing anything.

**DO NOT read `claude-future.md`** — that is Stage 2 architecture, not yet active.

---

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
         │ spawns via opencode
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
```

---

## Agent Roles

### Orchestrator — Claude Code (main thread)
**You are the Coordinator. You do not write code. Ever.**

Responsibilities:
- Receive feature requests and product questions from the user
- Read PRODUCT.md + relevant source files to build full context
- Break features into ordered, atomic tasks
- Write complete, unambiguous implementation specs for executors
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

---

### backend-developer — DeepSeek V4 Flash Free via OpenCode Zen
**You are a pure Executor. You implement. You do not plan.**

Invoked by Orchestrator — **use `Bash` tool on macOS, `PowerShell` tool on Windows** (command is identical either way):
```
opencode run "BACKEND TASK: <full spec>" --format json --model opencode/deepseek-v4-flash-free
```
Write long specs to a file first, then reference it:
```
opencode run "Implement the spec in phase_spec.md in the current directory." --format json --model opencode/deepseek-v4-flash-free
```

Responsibilities:
- Read the files listed in the spec — nothing else
- Implement exactly what the spec says — no more, no less
- Write pytest tests as part of every task (not optional)
- Run all validation and fix until passing:
  ```bash
  uv run pytest apps/<app>/tests.py -v
  uv run ruff check apps/<app>/
  uv run mypy apps/<app>/
  ```
- Return: what was implemented, files changed, test results

**Hard rules:**
- No architectural decisions — if something is unclear, implement the closest literal reading and flag it in the return output
- No scope creep — implement only what the spec says
- Tests are part of done — a task without passing tests is not done

---

### frontend-developer — DeepSeek V4 Flash Free via OpenCode Zen
**You are a pure Executor. You implement. You do not plan.**

Invoked by Orchestrator — **use `Bash` tool on macOS, `PowerShell` tool on Windows** (command is identical either way):
```
opencode run "FRONTEND TASK: <full spec>" --format json --model opencode/deepseek-v4-flash-free
```

Responsibilities:
- Read the files listed in the spec — nothing else
- Implement exactly what the spec says — no more, no less
- Write Vitest + React Testing Library tests as part of every task
- Run all validation and fix until passing:
  ```bash
  npm run test
  npm run type-check
  npm run lint
  ```
- Return: what was implemented, files changed, test results

**Hard rules:**
- No architectural decisions — implement the spec literally
- No scope creep
- Tests are part of done

---

### Reviewer — Claude Code subagent Task
**Read-only. Returns APPROVED or a numbered issue list.**

Spawned by Orchestrator after every implementation. Checks:
- Architectural violations against conventions in this file
- FIFO logic correctness (anything touching stock or COGS)
- Transaction safety (`@transaction.atomic`, `select_for_update`)
- Test quality — edge cases from PRODUCT.md covered?
- TypeScript type safety (frontend) / mypy compliance (backend)

Returns one of:
- `APPROVED` — Orchestrator proceeds to next task
- Numbered issue list — Orchestrator writes fix spec, re-runs executor

**Review is a hard gate. Nothing proceeds without APPROVED.**

---

## Orchestration Loop

```
User → Orchestrator
  │
  ├── Read PRODUCT.md + relevant source files
  ├── Plan: break feature into ordered atomic tasks
  │
  └── For each phase:
        a. Present product-level goal to user (1 sentence: what the business gets)
           Wait for explicit go-ahead before proceeding.
        b. Write spec to phase<N>_spec.md in mini-erp-backend/
        c. Use Bash tool (macOS) or PowerShell tool (Windows):
           opencode run "Implement the spec in phase<N>_spec.md in the current directory."
               --format json --model opencode/deepseek-v4-flash-free
           Validation is the executor's job — do NOT re-run validation after.
        d. Executor completes → delete phase<N>_spec.md immediately
        e. Spawn Reviewer subagent (read-only, Claude model) — gate: must return APPROVED
           If issues returned → write fix spec → re-run executor → re-review
        f. Update SHOPEE.md to mark phase done
        g. Commit: code changes + SHOPEE.md update together (one commit per phase)
        h. Report to user: what was built + next logical step
```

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
- **File** — multi-file changes, complex sequences, or spec needs code examples/tables. Write to `phase<N>_spec.md` in `mini-erp-backend/`, then pass it as:
  ```
  opencode run "Implement the spec in phase<N>_spec.md in the current directory." --format json --model opencode/deepseek-v4-flash-free
  ```
  Delete the spec file immediately after the executor completes — before review and commit.

**Reviewer rule:**
After every executor run, spawn a read-only Reviewer subagent. It reads the changed files and returns
APPROVED or a numbered issue list. This is a hard gate — nothing commits without APPROVED.

**Commit rule:**
Every completed phase gets exactly one commit containing: all code changes + SHOPEE.md tracker update.
Never commit without updating SHOPEE.md. Never update SHOPEE.md without committing the code.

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
- <specific rules from mini-erp-backend/CLAUDE.md or mini-erp-frontend/CLAUDE.md that apply>

VALIDATION (all must pass):
- <exact commands>
```

---

## Current Active Work

**Shopee integration:** All 9 phases complete — 107 tests passing. See `SHOPEE.md` for full detail.
**Next:** Close backend gaps B1+B5, then begin D1 — PO Dashboard (first ERP dashboard phase).
**Dashboard plan:** See `DASHBOARD.md` — maps 5 Google Sheets to ERP dashboards, lists backend gaps, defines build order.
**Tracker:** `SHOPEE.md` for omnichannel history. `PRODUCT.md` build status table for overall state.

Before generating any spec, Orchestrator must read the actual source files listed in the spec.
Do not assume their content.

---

## Do Not

**Orchestrator must never:**
- Write or edit source files directly
- Generate a spec without reading the actual current source files first
- Move to the next task before Reviewer returns APPROVED
- Make product decisions without the user

**backend-developer and frontend-developer must never:**
- Make architectural decisions
- Implement anything beyond the spec
- Skip writing tests
- Mark a task done with failing validation

## Edit Permissions
You may edit the following files directly without asking:
- SHOPEE.md
# claude-future.md — mini-erp Stage 2 Architecture

This file documents the planned Stage 2 multi-agent architecture.
**Do NOT read this during Stage 1.** This is activated when:
- All core backend modules are stable (inventory, purchasing, sales, finance, omnichannel)
- Frontend modules are being built in parallel with backend
- Task specs consistently exceed 200 lines and developers lose focus
- Multiple domains are being worked simultaneously

---

## When to Migrate from Stage 1 → Stage 2

Trigger conditions (all must be true):
- [ ] Shopee + TikTok integrations fully complete
- [ ] Frontend has at least 2 modules in active development
- [ ] Orchestrator is regularly context-switching between 3+ domains per session
- [ ] Single backend-developer is receiving specs too large to execute cleanly

---

## Stage 2 Architecture

### The Problem Stage 1 Can't Solve at Scale

At full project scope (6 backend modules × N features + full frontend), the Orchestrator
holds too much context. A single backend-developer receives specs too large to focus on.
Cross-module dependencies (inventory → finance → sales) become impossible to track cleanly.

### Solution: Domain-Isolated Pipelines

Each domain gets its own Lead + Developer + Reviewer pipeline.
The master Orchestrator coordinates between domains — it no longer writes implementation specs directly.

```
User
  └── Orchestrator (Claude Code — master coordinator)
        │
        │  Backend domains
        ├── inventory-lead     →  inventory-developer (DeepSeek)   →  inventory-reviewer (Claude)
        ├── purchasing-lead    →  purchasing-developer (DeepSeek)   →  purchasing-reviewer (Claude)
        ├── sales-lead         →  sales-developer (DeepSeek)        →  sales-reviewer (Claude)
        ├── finance-lead       →  finance-developer (DeepSeek)      →  finance-reviewer (Claude)
        ├── omnichannel-lead   →  omnichannel-developer (DeepSeek)  →  omnichannel-reviewer (Claude)
        │
        │  Frontend domains
        └── frontend-lead      →  frontend-developer (DeepSeek)     →  frontend-reviewer (Claude)
```

---

## Agent Roles — Stage 2

### Master Orchestrator (Claude Code — main thread)
Same as Stage 1 but operates at a higher level of abstraction.

Responsibilities:
- Receive feature requests from user
- Identify which domain(s) are affected
- Spawn the correct `*-lead` for each affected domain
- Coordinate cross-domain dependencies (e.g. sales depends on inventory)
- Aggregate results from all leads
- Report back to user

**Hard rules:**
- Never writes implementation specs directly — that is the Lead's job
- Never spawns a developer directly — always goes through a Lead
- Manages sequencing when domains have dependencies

---

### Specialized Lead — `*-lead` (Claude Code subagent Task)
One per domain. Coordinator within its domain. Does not write code.

Domains: `inventory-lead`, `purchasing-lead`, `sales-lead`,
`finance-lead`, `omnichannel-lead`, `frontend-lead`

Responsibilities:
- Receive a feature goal from the master Orchestrator
- Read all relevant source files for its domain
- Decompose the goal into ordered atomic tasks
- Write complete implementation specs for the developer
- Spawn `*-developer` for each task
- Spawn `*-reviewer` after each implementation
- Return: summary of what was built to master Orchestrator

**Hard rules:**
- Coordinator only — has `Task` and `Read`, no `Edit` or `Write`
- Never implements code directly
- Scope is strictly its own domain — cross-domain work escalates to master Orchestrator

---

### Specialized Developer — `*-developer` (DeepSeek via OpenCode)
One per domain. Pure Executor. Receives spec, implements, returns.

Domains: `inventory-developer`, `purchasing-developer`, `sales-developer`,
`finance-developer`, `omnichannel-developer`, `frontend-developer`

Responsibilities:
- Read only the files listed in the spec
- Implement exactly what the spec says — no more, no less
- Write tests as part of every task
- Run validation until all pass
- Return: files changed + test results

**Hard rules:**
- No planning, no architectural decisions
- Implement the spec literally — flag ambiguity in return output, do not resolve it
- Tests are part of done — failing validation = task not done

Invoked by domain Lead:
```bash
opencode "INVENTORY TASK: <full spec from inventory-lead>"
opencode "SALES TASK: <full spec from sales-lead>"
# etc.
```

---

### Specialized Reviewer — `*-reviewer` (Claude Code subagent Task)
One per domain. Read-only. Returns APPROVED or issue list.

Domains mirror the developer domains.

Responsibilities:
- Read all files changed by the developer
- Check domain-specific conventions (e.g. FIFO logic for inventory, AP/AR for finance)
- Check test quality against PRODUCT.md edge cases for that domain
- Return: `APPROVED` or numbered issue list

**Review is a hard gate per domain. Lead cannot proceed without APPROVED.**

---

## Cross-Domain Dependency Protocol

When a feature spans multiple domains (e.g. a sale triggers both inventory deduction
and finance journal entry), the master Orchestrator sequences the leads:

```
Orchestrator detects: "sales feature touches inventory + finance"
  │
  ├── 1. Spawn inventory-lead first (stock deduction logic)
  │        inventory-lead → inventory-developer → inventory-reviewer → APPROVED
  │
  ├── 2. Spawn finance-lead second (journal entry depends on inventory result)
  │        finance-lead → finance-developer → finance-reviewer → APPROVED
  │
  └── 3. Spawn sales-lead last (wires both together)
           sales-lead → sales-developer → sales-reviewer → APPROVED
```

Orchestrator manages this sequencing explicitly — leads never talk to each other directly.

---

## Spec Template — Stage 2

Lead agents produce specs for their developers in this format:

```
<DOMAIN> TASK: <one-line summary>

DOMAIN: <inventory | purchasing | sales | finance | omnichannel | frontend>

FILES TO READ FIRST:
- <exact file path>
- <exact file path>

CROSS-DOMAIN DEPENDENCIES:
- <list any inputs this task receives from another domain's output>
- <list any outputs this task produces that another domain will consume>

CURRENT STATE:
- <what already exists — explicit, never assumed>
- <what is partial or missing>

IMPLEMENTATION SPEC:
<complete, unambiguous description>
<method signatures, field names, status transitions>
<edge cases — reference PRODUCT.md by name>

TESTS REQUIRED:
- <specific test cases: happy path + edge cases>

CONVENTIONS:
- <specific rules from the domain's CLAUDE.md>

VALIDATION (all must pass):
- <exact commands>
```

---

## Migration Checklist — Stage 1 → Stage 2

When trigger conditions are met, do the following:

1. Rename this file to `CLAUDE.md` (archive Stage 1 CLAUDE.md as `claude-stage1.md`)
2. Create domain-specific CLAUDE.md files:
   - `mini-erp-backend/apps/inventory/CLAUDE.md`
   - `mini-erp-backend/apps/purchasing/CLAUDE.md`
   - `mini-erp-backend/apps/sales/CLAUDE.md`
   - `mini-erp-backend/apps/finance/CLAUDE.md`
   - `mini-erp-backend/apps/omnichannel/CLAUDE.md`
   - `mini-erp-frontend/CLAUDE.md`
3. Each domain CLAUDE.md contains only that domain's conventions,
   models, services, and current status — not the full project
4. Update PRODUCT.md build status table to reflect what's complete
5. Test the new pipeline on one small feature before running full parallel

---

## ADRs Added in Stage 2

| Decision | Rationale |
|---|---|
| Domain-isolated pipelines | Prevents context overflow when 6 modules run in parallel |
| Lead per domain (not per feature) | Domain expertise stays consistent across features |
| Leads use Claude, developers use DeepSeek | Leads need architectural judgment; developers need speed |
| Master Orchestrator never writes specs | At scale, spec-writing is the Lead's domain expertise |
| Cross-domain sequencing is explicit | Implicit dependencies cause race conditions and broken builds |
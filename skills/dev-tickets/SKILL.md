---
name: dev-tickets
description: Break an approved /dev spec into tracer-bullet tickets, each declaring its blocking edges, saved as tickets.md in the vault planning scope. Invoked by /dev at the tickets stage; also when the user asks to split a /dev spec into tickets.
---

# Dev Tickets

Break a spec into a set of **tickets** — tracer-bullet vertical slices, each declaring the tickets that **block** it.

## Process

Resolve `<information>` and the planning scope using `~/.claude/rules/knowledge-map.md` before discovering or writing planning files.

### 1. Gather context

Read the spec passed as the argument (`<information>/development_planning/<slug>/spec.md`) in full. Refuse if its header isn't `Status: approved` — /dev never splits an unapproved spec.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so (via `explorer`) to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests) — vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first
- **One ticket = one repo.** If the repo is a workspace of nested repos (its `CLAUDE.md` says so), each ticket targets exactly ONE of them, declared on a `**Repo:**` line. A feature needing several becomes multiple tickets linked by **Blocked by** and the contract pinned in the spec (e.g. a backend ticket for the endpoint, a frontend ticket that consumes it). The "complete path" then runs through that one repo's layers. `dev-build` implements one ticket = one repo per session.

</vertical-slice-rules>

Give each ticket its **blocking edges** — the other tickets that must complete before it can start. A ticket with no blockers can start immediately.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change — rename a column, retype a shared symbol — whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket — green is promised only there.

### 4. Quiz the user

Present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behaviour this ticket makes work

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct — does each ticket only depend on tickets that genuinely gate it?
- Should any tickets be merged or split further?

Iterate until the user approves the breakdown.

### 5. Write the tickets file

Write `<information>/development_planning/<slug>/tickets.md`: all tickets in dependency order (blockers first), each with its "Blocked by" listing the titles it depends on, every ticket `Status: open`. Use the template below.

<tickets-file-template>

# Tickets: <short name of the work>

A one-line summary of what these tickets build. Spec: [spec.md](spec.md).

Work the **frontier**: any `open` ticket whose blockers are all `done`. For a purely linear chain that means top to bottom.

## <Ticket title>

**Status:** open

**Repo:** <sub-repo> (only in a workspace of nested repos)

**What to build:** the end-to-end behaviour this ticket makes work, from the user's perspective — not a layer-by-layer implementation list.

**Blocked by:** the titles of the tickets that gate this one, or "None — can start immediately".

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2

## <Ticket title>

...

</tickets-file-template>

`Status:` moves `open` → `claimed` → `done` (direct) or `open` → `claimed` → `review` → `done` (PR mode: `done` once the PR is merged); only /dev and `dev-build` change it.

Avoid specific file paths or code snippets — they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts — not a working demo, just the important bits.

Work the frontier one ticket at a time with `/dev`, clearing context between tickets.

---
name: orchestrate-ticket
description: Orchestrate one single-repo ERP ticket end-to-end in a single session — delegate to the repo's executor agent, run the two-axis /code-review-mini-erp skill, loop fixes, then commit the sub-repo and bump the outer gitlink. Use when the user types /orchestrate-ticket <ticket-id>.
disable-model-invocation: true
---

# Orchestrate Ticket (one ticket = one repo)

Work ticket $ARGUMENTS through the full implement → review → commit pipeline. You
are the orchestrator in the **outer workspace** main session; you do NOT write
code yourself — you delegate.

This is a **two-repo workspace** (`mini-erp-backend/` Django + `mini-erp-frontend/`
React). **One ticket targets exactly one repo** — its `**Repo:**` line says
`backend` or `frontend`. A feature that needs both is several tickets linked by
`Blocked by:` and the API contract pinned in the spec; you run each ticket in its
own fresh session. Never touch both repos in one invocation.

## 1. Prepare

- Read the ticket $ARGUMENTS from `tickets.md`. Note its
  `**Repo:**` value — this selects everything below. If it's missing, stop and
  ask the user which repo the ticket targets.
- Check blockers: if the ticket's `Blocked by:` names tickets that aren't marked
  done, stop and tell the user. If the ticket doesn't exist, stop.
- Read the feature's spec/PRD (`scratch/<feature>/PRD.md`) if the ticket
  references one — especially the **API contract**, which the executor must
  honour verbatim.
- Read the target repo's domain doc via `CONTEXT-MAP.md` — `mini-erp-backend/CONTEXT.md`
  for a backend ticket, `mini-erp-frontend/CONTEXT.md` for a frontend ticket —
  plus any ADRs the ticket touches. Read ONLY the target repo's context; keep
  the session single-repo focused.
- Record the **fixed-point**: the target sub-repo's current HEAD.
  - backend: `git -C mini-erp-backend rev-parse HEAD`
  - frontend: `git -C mini-erp-frontend rev-parse HEAD`

## 2. Implement

Call the executor for the ticket's repo via the Agent tool — `backend` for a
backend ticket, `frontend` for a frontend ticket. Subagents don't share your
context, so the delegation prompt MUST contain everything they need:

- the full ticket text and its acceptance criteria,
- the relevant `CONTEXT.md` glossary entries,
- the **API contract** from the spec (exact endpoint + request/response shape),
- referenced ADR contents.

The executor works test-first (`/tdd-mini-erp`), cutting the complete path through that
one repo's layers. Wait for its result. Spot-check non-trivial claims — executor
self-reports have been wrong before in this project; never proceed to review on
an unverified VALIDATION.

## 3. Review

**You (the orchestrator) invoke the `/code-review-mini-erp` skill yourself** via the Skill
tool — this is model-invoked as part of the pipeline; the user does NOT type
`/code-review-mini-erp`. Pass it the fixed point so it doesn't stop to ask. It's the
Matt Pocock two-axis review (Standards + Spec), run on the single-repo diff:

- **fixed point** = the SHA recorded in step 1.
- **spec** = the ticket text (and the PRD if referenced).
- **standards source** = `.claude/rules/backend.md` for a backend ticket,
  `.claude/rules/frontend.md` for a frontend ticket (plus the Fowler smell
  baseline the skill always carries).

Because the ticket is single-repo, the diff is single-repo — the review stays
focused on one repo by construction. Wait for both axes to report.

## 4. Fix loop

If either axis reports a **hard** finding (a documented-standard breach or a
missing/incorrect spec requirement): call the same executor again with those
findings as the brief, then re-run `/code-review-mini-erp`. **Maximum 2 fix loops.** If
hard findings remain after 2 loops, stop, present both reports, and ask the user
how to proceed.

## 5. Finish

Only when the review is clean:

1. Run the target repo's full suite from the workspace root (directory flag,
   never `cd` in — see `shell-and-git.md`) — backend: `pytest`; frontend:
   `npm run test && npm run type-check && npm run lint`. If red, stop — never
   commit on red.
2. Commit **inside the sub-repo** with a message referencing the ticket id
   (imperative, no attribution trailers — see `.claude/rules/commit.md`).
3. Record the sub-repo bump in the **outer** repo:
   `chore: bump mini-erp-<side> — <summary>`, and update `PRODUCT.md` in
   the same unit (never commit code without the tracker update).
4. Mark the ticket done in `tickets.md`.
5. Present to the user: the two `/code-review-mini-erp` reports, files changed, and
   suggest `/clear` before the next ticket.

Never skip the review step. Never commit on red tests. Never batch multiple
tickets, and never edit both repos, in one invocation.

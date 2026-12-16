---
name: dev-build
description: Build one /dev ticket end to end in a single session — delegate to the implementer agent (test-first), run the dev-review gate, loop fixes, run the repo's full gate, then commit — directly or through a branch + PR, as the repo's rules decide. Invoked by /dev at the build stage and on the small path.
---

# Dev Build (one ticket = one repo)

Work one ticket through implement → review → commit (→ PR, if the repo's rules say so). You are the orchestrator in the
main session; you do NOT write code yourself — you delegate to `implementer`.

**Input**, one of:

- **Big path**: `<slug> <ticket title>` — the ticket in `<information>/development_planning/<slug>/tickets.md`,
  already `Status: claimed` by /dev.
- **Small path**: the outcome /dev agreed with the user, passed inline as the ticket. No
  `tickets.md`; skip every step that reads or writes it.

**One ticket targets exactly one repo.** In a workspace of nested repos, the ticket's `**Repo:**`
line names which; that sub-repo is the *target repo* below. Otherwise the target repo is the repo
itself. Never touch two repos in one invocation.

Resolve `<information>` and the planning scope using `~/.claude/rules/knowledge-map.md` before discovering or writing planning files.

## 1. Prepare

- Read the ticket. Note its `**Repo:**` value if the workspace has nested repos; missing → stop
  and ask which repo it targets.
- Check blockers: any `Blocked by:` ticket not `done` → stop and tell the user (a `review` ticket
  isn't done until its PR is merged). Exception: a ticket with `**Stacked on:** PR #<n>
  (\`<branch>\`)` may have that one blocker in `review` — **stacked**: below, `<base>` is that
  branch (cut from `origin/<branch>`, `gh pr create --base <branch>`, body starts
  `Stacked on #<n>`). Ticket not found → stop.
- Read `<information>/development_planning/<slug>/spec.md` — especially any **contract** (endpoint +
  request/response shape) the implementer must honour verbatim, and its Testing Decisions (the
  agreed seams).
- Read the target repo's domain doc (`CONTEXT.md`, or via `CONTEXT-MAP.md`) plus any ADRs the
  ticket touches. Read ONLY the target repo's context.
- Read the target repo's `CLAUDE.md` / `.claude/rules/` for its test, type-check, lint, and commit
  rules — and its **integration mode**:
  - **PR** — the rules say work lands through a branch + pull request (they name the branch
    prefixes, base branch, and what may or may not be committed outside the target repo).
  - **Direct** — the rules say nothing about branches/PRs: commit on the current branch.
- PR mode: cut the ticket branch from a freshly fetched base, named per the repo's rules:
  `git -C <target repo> fetch origin` then
  `git -C <target repo> checkout -b <prefix>/<ticket-slug> origin/<base>`.
- Record the **fixed point**: `git -C <target repo> rev-parse HEAD`.

## 2. Implement

Before calling, plan in this session:

- **Assumptions**: list any the ticket and spec don't settle. Unsettled one → ask the user; don't
  bake a guess into the brief. Ticket reads more than one way → present the readings; don't pick
  one silently.
- **Simpler path**: if a simpler approach meets the acceptance criteria, say so and let the user
  pick. Never swap it in silently.
- **Plan**: short numbered steps, each with its verify check (test name or command).

Call the `implementer` agent. Subagents don't share your context, so the brief MUST contain
everything it needs:

- the full ticket text and its acceptance criteria,
- the plan, with each step's verify check,
- the relevant `CONTEXT.md` glossary entries,
- the **contract** from the spec, verbatim,
- the agreed seams (spec Testing Decisions),
- referenced ADR contents,
- the target repo's test / type-check / lint commands,
- "Work test-first: read and follow `~/.claude/skills/dev-tdd/SKILL.md`. Don't commit."

Build the brief from the files, not from this session's chat — stale or abandoned details from
the conversation must not leak in.

Wait for its result. Spot-check non-trivial claims — executor self-reports have been wrong
before; never proceed to review on an unverified VALIDATION.

## 3. Review

Invoke the `dev-review` skill yourself via the Skill tool — the user does NOT type it. Pass:

- **fixed point** = the SHA recorded in step 1 (the work is uncommitted; review the working tree).
- **spec** = the ticket text plus `spec.md` (small path: the inline outcome).
- **standards source** = the target repo's documented standards (plus the smell baseline the
  skill always carries).

The ticket is single-repo, so the diff is single-repo by construction. Wait for all three axes.

## 4. Fix loop

If any axis reports a **hard** finding (a documented-standard breach, Speculative Generality, a
missing/incorrect spec requirement, scope creep, or a confirmed critical/high/medium security
finding): call `implementer` again with those findings as the brief, then re-run
`dev-review`. Wait for all three axes, then send every finding of the round, plus answers to
the implementer's open questions, in **one** brief; never one message per finding, and don't
message the implementer while it runs. **Maximum 2 fix loops.** If hard findings remain after 2 loops, stop, present
all three reports, and ask the user how to proceed.

## 5. Finish

Only when the review is clean:

1. Have `explorer` (Haiku) run the target repo's full gate (from its `CLAUDE.md` / rules), with
   the tool's directory flag — never `cd` in. Red → output back to `implementer`. Never commit on red.
2. Commit inside the target repo, message naming the ticket title, following the repo's commit
   rules and the global commit-message rules.
3. Integrate, per the mode from step 1:
   - **PR**: `git -C <target repo> push -u origin <branch>`, then `gh pr create` against the
     base, body = the three `dev-review` reports. Never merge it. Big path: set the ticket
     `Status: review` and add `**PR:** <url>` in `tickets.md`.
   - **Direct**: big path: set the ticket `Status: done` in `tickets.md`.
4. `tickets.md` lives in the vault planning directory. Update it there; any Git history for it belongs to the vault. Do other
   post-commit steps (gitlink bump, product tracker) **only if the repo's rules ask for them**.
5. Present: the three `dev-review` reports, files changed, commit SHA(s), PR URL (PR mode).
   PR mode: the user reviews and merges.

Never skip the review step. Never commit on red tests. Never merge a PR. Never commit to the base
branch in PR mode. Never batch multiple tickets, and never edit two repos, in one invocation.

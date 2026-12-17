---
name: dev
description: Build a feature through planning, an approved spec, tickets, implementation and review. Resume from saved files and work on one decision or build ticket at a time; the session budget in rules/user-preferences.md decides whether the next one runs in the same session. Use when the user invokes $dev [feature] in Codex or /dev [feature] in Claude Code.
disable-model-invocation: true
---

# /dev

Stages:

plan → spec → user approves spec → tickets → build → done.

Small work uses §4. No stage starts before its prerequisites are complete.
Resume from files; never depend on transcript-only state.

Follow rules/model-routing.md:

- Main Opus plans, makes decisions and reviews results.
- Haiku explorer gathers context and evidence.
- Sonnet implementer changes source code and writes tests.
- Haiku explorer runs tests and build verification, and returns the output.
- The main-Sonnet exception remains as defined in that rule.

Batch related unknowns into one explorer request. Ask the assigned agent
for missing evidence instead of repeating its searches or tests.

Requires Matt Pocock's skills installed globally (`npx skills add mattpocock/skills -g`):
§3, §5 and §6 read the installed `wayfinder` and `to-spec` skills, and §10 reads
`setup-matt-pocock-skills`. The paths below are that installer's defaults.

Load a stage's skill only when entering that stage. Curated note lookups
and writes follow /note's Haiku/Sonnet routing.

## 1. Resolve context

- Repo: `git rev-parse --show-toplevel`.
- Commands, gates and commit/PR rules: the repo's CLAUDE.md and
  .claude/rules/.
- Information directory: resolve `<information>` with `~/.local/bin/resolve-information "<checkout-root>"`. See `~/.claude/rules/knowledge-map.md` if no route resolves.
- Feature: Title Case name and kebab-case slug, never a Jira key.
- Planning directory S: `<information>/development_planning/<slug>/`. Follow the scope naming rules in `<ai-skills>/references/information-dir.md`.

Use explorer for the relevant vault lookup and saved-state discovery.
Return paths, stage evidence, unresolved items and gaps, not full files.

Without an argument, list unfinished planning scopes and `/dev` entries
under Open in topic notes. One → resume it. Several → ask which.
None → ask for the idea.

### Development planning

Create the scope directory only for confirmed big work. Small work uses the topic note.
Resolve its location using `~/.claude/rules/knowledge-map.md`. Write directly to the vault;
planning files are working records managed by this workflow and do not trigger /note.

## 2. Determine the stage

When build tickets exist, refresh their PR state once per invocation
using §8.1, then apply the complete table below.

First matching row wins:

| Saved state | Stage |
|---|---|
| Active `/dev <Feature>: small` Open entry | Small (§4) |
| Completed small effort, no active Open entry | Done (§9) |
| Map has `Status: charting` | Plan: finish charting (§3) |
| No saved records for this feature | New (§3) |
| Open decision ticket or non-empty map Not yet specified | Plan (§5) |
| Planning complete; spec absent or `Status: needs-update` | Spec (§6) |
| Spec has `Status: draft` | Finish/review draft and request approval (§6) |
| Spec approved; tickets absent, draft or for an older spec revision | Tickets (§7) |
| Current ticket set ready; any ticket not done | Build (§8) |
| Planning complete, current spec approved, current tickets ready and all done, no pending maintenance | Done (§9) |

A decision ticket is open unless its status is `resolved` or `out-of-scope`.

Do not infer approval from the existence of tickets. Conflicting or
incomplete records require recovery from the saved evidence before
advancing; never silently restart the effort or reset ticket statuses.

For older files without revision/readiness headers, verify the existing
approval and completeness evidence once before adding those headers.

Say the stage in one line before acting.

## 3. New effort and initial charting

Start from the user's goal, existing vault knowledge and a bounded
explorer check where needed to establish scope.

Propose:

- small: no unresolved design question, roughly 1–2 files, fits this session;
- big: anything else.

The user confirms or overrides the size. Do not load wayfinder merely
to classify a known small change.

Small → §4.

Big:

1. Establish the vault planning directory.
2. Before long work, save the accepted goal and confirmed size in map.md,
   with `Status: charting` and the next charting step.
3. Read ~/.claude/skills/wayfinder/SKILL.md and follow Chart the map
   steps 1–6 with the tracker in §10.
4. Preserve the checkpoint while charting. On resume, continue from it
   without repeating the size approval.
5. When charting is complete, set `Status: charted`, save the map and
   decision tickets, and capture:
   `/dev <Feature>: plan — map charted`.
6. Stop with §12.

## 4. Small path

Use one vault topic note. No feature planning files.

On resume, inspect the saved checkpoint before invoking dev-build.

If the checkpoint is `small — review`:

- PR OPEN: report the waiting state; do not rebuild completed work.
  Resume implementation only for an actual requested change.
- PR MERGED: record completion and remove the Open entry.
- PR CLOSED without merge: record the blocker and determine the next
  action; do not mark it done.

Otherwise:

1. Preserve the agreed outcome, decisions and reasons, and:
   `/dev <Feature>: small — implementing`.
   Include branch/worktree, fixed point when established, verification
   state, next step and blocker as needed for recovery.

2. Invoke dev-build with the agreed outcome as the ticket and the saved
   checkpoint. Explicitly keep the small-path records in the topic note;
   do not create feature planning files.

3. dev-build implements test-first through implementer, runs mandatory
   dev-review, fixes findings, runs the required gates, and commits or
   opens a PR according to repo rules. It returns checkpoint/note changes
   to /dev for §11.

4. Direct completion → move the outcome into Decisions/Findings, identify
   `/dev <Feature>` as complete, link `<repo>@<sha>`, and remove Open.

5. Open PR → retain `small — review`, its PR and next step. Interrupted
   work → retain the actual checkpoint and blocker.

Report the result and note path, then stop.

## 5. Plan stage

Read wayfinder and follow Work through the map with §10.

Resolve one decision ticket at a time. After each, apply the session
budget in `<ai-skills>/rules/user-preferences.md`: under ~100k context,
continue with the next one here; otherwise hand over. This overrides
wayfinder's one-ticket-per-session cap.

Update the decision ticket, map and graduated fog as work proceeds.
Collect the decision, one-line reason and source for §11.

If a decision materially changes an existing spec's scope or acceptance
criteria, immediately mark that spec `Status: needs-update` and its
ticket set `Status: draft`. Persist this before any handoff. Citation or
explanation changes alone do not invalidate approval.

When no decision ticket remains open and Not yet specified is empty,
re-evaluate the stage. Continue to Spec if it is next and budget permits;
otherwise checkpoint and stop. A build ticket starts in this session only
under the session budget.

## 6. Spec stage

Read ~/.claude/skills/to-spec/SKILL.md with these overrides:

- Source: map and linked decision tickets, zooming only as needed.
- No new interview.
- Destination: S/spec.md.
- Header:

  Status: draft
  Revision: <integer>
  Decisions: map.md

Describe what gets built. Keep rationale in decision tickets and link it.

For a material revision, increment Revision, preserve relevant history,
and leave approval pending. Finish an incomplete draft before asking
the user to approve it.

Capture the spec link and:
`/dev <Feature>: spec draft, awaiting approval`.

Ask the user to approve the complete spec.

- Approved → save `Status: approved`, then §7.
- Changes requested → revise and ask again.

Never create or reconcile build tickets against an unapproved spec.

## 7. Tickets stage

Invoke dev-tickets with the approved spec path. Keep its user review of
the breakdown.

S/tickets.md records:

- Link to spec.md.
- `Spec revision: <approved revision>`.
- File-level `Status: draft` while preparing/reconciling.
- `Status: ready` only when the breakdown review is complete.

Each new ticket has an ID/title, `Status: open`, `Blocked by:` and
acceptance criteria.

When reconciling existing tickets, preserve their IDs, statuses,
branch/worktree checkpoints and PR links. Update affected work or add
remediation tickets; do not recreate all tickets as open.

Capture `tickets ready, N open`. Building starts in this session only
under the session budget; otherwise hand over.

## 8. Build stage

### 8.1 Refresh PR state

Once per invocation, gather current state for review tickets:

`gh pr view <PR url> --json state`

- MERGED → mark done.
- OPEN → retain review.
- CLOSED without merge → retain review with an explicit blocker.

If a stacked parent merged, record pending branch/base maintenance for
the child. Do not modify several child branches during this refresh.

Save the observed state, then return to the full §2 resolver. All tickets
being done does not bypass planning, current-spec approval or ticket
readiness.

### 8.2 Resume or select one ticket

First consider existing claimed work.

Record and inspect owner/session, branch/worktree and checkpoint.
An inactive prior claim for this effort can be resumed by the intended
fresh session; update its owner. Do not take over another active worker's
claim. If ownership is unclear, resolve that before editing its work.

Multiple claimed tickets require identifying the intended one; do not
claim an additional ticket to avoid the ambiguity.

If there is no claimed work to resume:

1. Select a review ticket requiring pending stack maintenance, if any.
2. Otherwise select the first open ticket whose blockers are all done.
3. It may instead be stackable when exactly one blocker is an OPEN,
   unblocked review PR in the same repo and all other blockers are done.

Two or more review blockers, a cross-repo review blocker, an open/claimed
blocker, a closed unmerged PR, or unresolved stack maintenance prevents
stacking on that blocker.

Choose an eligible ticket yourself; do not ask the user to choose the
frontier. If none is eligible, report the blocking tickets/PRs and stop.

Before implementation, set the selected open ticket to claimed. Record
owner, branch/worktree and next step. When stacking, add:

`Stacked on: PR #<n> (<blocker branch>)`

Say that it is stacked in the stage line.

### 8.3 Perform the selected work

For a normal build or resumed claim:

Invoke `dev-build <slug> <ticket title>` with the saved checkpoint.

It uses implementer, dev-tdd, mandatory dev-review, the repair loop,
the required repo gate, and the repo's commit/PR rules.

Inspect and continue existing work instead of recreating it. Reuse prior
verification only when the relevant code/environment are unchanged and
the applicable gate permits reuse. Main reviews the agent's evidence;
it does not repeat the agent's execution.

Do not commit with failing gates. Record:

- done for direct completed work;
- review with the PR URL for an open PR.

For selected stack maintenance:

Delegate branch changes to implementer. Fetch the current base; when a
squash-merged parent requires integration, merge the base into the child
branch rather than rebasing it.

Apply the required review and verification gates to changed code before
finalizing the update. Push only under existing repo/session authorization.

Retarget the child PR to the repo base as required:

`gh pr edit <child PR url> --base <repo base>`

Remove Stacked on only after the required branch, push and PR-base changes
succeed. Otherwise preserve the pending action and blocker.

Stack maintenance consumes this session's one build-ticket slot.

### 8.4 Checkpoint and stop

Save ticket state, owner, branch/worktree, verification outcome, next
step and blockers. At a normal handoff, mark the claim available for the
next session while preserving its claimed status and checkpoint.

Capture material decisions and `N of M tickets done` through §11.
Then §12.

Start another build ticket in this session only under the session
budget, after this one's checkpoint is saved.

## 9. Done

Capture the completed outcome with commit/PR links and remove the
feature's Open entry.

If the note already accurately records completion, leave it unchanged.

Report the feature, commits/PRs and note path.

## 10. Tracker

When using wayfinder, read:

~/.agents/skills/setup-matt-pocock-skills/issue-tracker-local.md

Put this in the map's Notes:

`Tracker: local markdown (issue-tracker-local.md) + /dev §10 overrides.`

Follow its layout with these overrides:

- Build tickets live together in S/tickets.md.
- Research lives in S/research/<name>.md and is linked from the decision
  ticket's Answer. Do not create a research branch.
- Preserve the charting checkpoint required by §3.
- Map, specs, research and tickets live in the vault planning directory. Their Git history belongs to the vault.

## 11. Vault checkpoints

Invoke /note capture with one compact batch containing:

- Subject and target note when known.
- Established decisions and one-line reasons.
- Material new findings, with sources and environment labels.
- Exact `/dev <Feature>: <state>` Open entry.
- Next step, blocker, branch/worktree and PR where relevant.
- Planning, commit and PR links.

Main Opus owns judgments. /note's Sonnet writer applies the batch.

Nested stage skills return changes to /dev instead of independently
invoking /note for the same checkpoint.

Flush once before a session boundary, approval pause or handoff, and
before long work when needed for recovery. Do not invoke the writer for
unchanged facts or after every lookup.

Working planning updates happen directly as needed. Curated notes keep
decisions and reasons; the planning directory keeps detailed evidence. Link rather than
duplicate that detail.

A failed sync must be reported with the local recovery state. Never
claim a note was committed or backed up when that step failed.

## 12. Handoff

Ensure the work needed for recovery is saved before presenting a fresh
session as ready. If saving is blocked, report what remains unsaved.
A failed push may still leave a usable local commit; say so accurately.

Hand over with the `session-handover` skill (hand-over rule in `<ai-skills>/rules/user-preferences.md`).
Give the next-session command as `$dev <Feature>` in Codex and
`/dev <Feature>` in Claude Code.

Never skip approval or review gates, commit on red, hide state only in
the transcript, or start another decision/build ticket when the session
budget says hand over.
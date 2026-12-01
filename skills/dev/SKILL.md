---
name: dev
description: One entry point for building a feature end to end — plan (wayfinder) → spec → tickets → implement → code review — resuming from files each session. Use when the user types /dev [feature].
disable-model-invocation: true
---

# /dev

Drive one feature from loose idea to reviewed, committed code. Stages run in order and **no stage
starts before the previous one is done**:

plan → spec → **user approves spec** → tickets → build (one ticket per session) → done.

`/dev` is **stateless**: every invocation works out the stage from files (`.scratch/` + vault), does
that stage's work, and stops at the stage's session boundary. Nothing lives only in the transcript.

Model routing (`rules/model-routing.md`) holds throughout: this session plans and writes docs;
`explorer` explores; `implementer` makes every source-code change.

## 1. Resolve the context

- **Repo** = `git rev-parse --show-toplevel` of the working directory. Repo-specific commands
  (test, lint, types, commit rules) come from that repo's own `CLAUDE.md` / `.claude/rules/`.
- **Scratch** = `<repo>/.scratch/<slug>/` — map, decision tickets, research, spec, build tickets.
  `.scratch` is a symlink to `<vault>/plans/<repo>/`; missing → create it first: `mkdir -p <vault>/plans/<repo> && ln -s <vault>/plans/<repo> <repo>/.scratch`.
  Local-only (global git ignore); never committed.
- **Vault** = resolved as the `note` skill does (by repo location). Every vault write goes
  through `note` (§11).
- **Feature**: `$ARGUMENTS`, in two spellings — `<Feature>` (Title Case, vault) and `<slug>`
  (kebab-case, `.scratch/`). Never a Jira key.
  - No argument → list in-progress efforts: `<repo>/.scratch/*/` not done per §2, plus
    `## Open` bullets starting `/dev` in topic notes. One → resume it. Several → ask which.
    None → ask for the idea (new effort).

## 2. Work out the stage

Check top to bottom; the first row that matches is the stage.

`S` = `<repo>/.scratch/<slug>/`. A decision ticket is open unless `Status: resolved` or
`out-of-scope`.

| Files say | Stage |
|---|---|
| Nothing exists for this feature | **New** (§3) |
| Topic note `## Open` has `/dev … small` bullet | **Small**, resume where the bullet says (§4) |
| `S/issues/` has an open ticket, or `S/map.md` `## Not yet specified` is non-empty | **Plan** (§5) |
| Map done, no `S/spec.md` | **Spec** (§6) |
| `spec.md` has `Status: draft` | **Approve** (§6) |
| `spec.md` `Status: approved`, no `S/tickets.md` | **Tickets** (§7) |
| `tickets.md` has a ticket not `done` | **Build** (§8) |
| Every ticket `done` (after the PR refresh in §8) | **Done** (§9) |

Say the stage in one line before acting ("Plan — 3 open tickets, taking *<name>*").

## 3. New effort

1. Read `~/.claude/skills/wayfinder/SKILL.md` and follow **Chart the map** steps 1–2 only: name
   the destination, then map the frontier breadth-first. (Wayfinder can't be invoked via the
   Skill tool; read and follow it.)
2. **Propose a size** from that outcome; the user confirms or overrides:
   - **small** — no fog, ~1–2 files, fits this session → §4.
   - **big** — anything else → continue wayfinder **Chart the map** steps 3–6 using the tracker
     (§10), record the effort via §11 (`## Open`: `/dev <Feature>: plan — map charted`), then
     stop. Charting is one session's work.

Ask it in the user's question format, e.g. "no fog, change is `orders/services.py` + its test →
**small**."

## 4. Small path (same session, straight through)

Records: **one vault topic note only** (§11). No `.scratch/` files.

1. Record via §11: decisions + why; `## Open` bullet `/dev <Feature>: small — implementing`.
2. Invoke `dev-build` with the agreed outcome as the ticket (no `tickets.md`): it records the
   fixed point, implements test-first via `implementer`, runs `dev-review`, fixes, commits.
3. Record via §11: the outcome moves from `## Open` into `## Decisions`/`## Findings`, linking
   the commit (`<repo>@<sha>`) or the PR URL. Report the commit/PR and note path.

## 5. Plan stage (big) — one decision ticket per session

1. Read `~/.claude/skills/wayfinder/SKILL.md`; follow **Work through the map** with the tracker
   (§10). The map's `## Notes` already points wayfinder at it.
2. Resolve **one** ticket (research tickets excepted, as wayfinder allows). Record the answer,
   update the map, graduate fog. Record the decision + why via §11.
3. If no open tickets remain and `## Not yet specified` is empty → the map is done; continue to
   §6 if budget allows, else stop.
4. Otherwise stop and hand over (§12).

## 6. Spec stage (big)

1. Read `~/.claude/skills/to-spec/SKILL.md` and follow it, with these overrides:
   - Source = the map + the decision tickets it links (zoom as needed); no interview.
   - Publish to `<repo>/.scratch/<slug>/spec.md`. Header:
     ```
     Status: draft
     Decisions: map.md
     ```
   - State **what** gets built. Decision rationale stays in the decision tickets (`issues/`);
     link them, don't copy them.
2. Record via §11: `## Links` gets the spec path; `## Open` → `spec draft, awaiting approval`.
3. **Ask the user to approve the spec.** Approved → `Status: approved`, continue to §7. Changes
   requested → edit, ask again. Never split tickets from an unapproved spec.

## 7. Tickets stage (big)

1. Invoke `dev-tickets` with the spec path. It quizzes the user on the breakdown, then writes
   `<repo>/.scratch/<slug>/tickets.md` — every ticket with `Status: open`, `Blocked by:`, and
   acceptance criteria; header links back to `spec.md`.
2. Record via §11: `## Open` → `tickets ready, N open`.
3. Stop and hand over (§12). Building starts in a fresh session.

## 8. Build stage (big) — one ticket per session

1. Refresh PR tickets: for each `Status: review` ticket, `gh pr view <PR url> --json state` —
   `MERGED` → set `Status: done`; still open → it stays `review`. A ticket with `**Stacked on:**`
   whose parent just merged → `gh pr edit <its PR url> --base <repo base>`, drop its
   `Stacked on:` line; if the parent was squash-merged, `git merge origin/<base>` into the stacked
   branch and push (never rebase) so the parent's commits leave its diff.
2. Pick the **frontier**: first ticket in `tickets.md` that is `open` with every `Blocked by:`
   ticket `done` — or **stackable**: every blocker `done` except exactly one in `review`, in the
   **same repo**. Decide this yourself; don't ask. Stackable → stack on that blocker's PR and say
   so in the stage line. Two+ blockers in review, a review blocker in another repo, or a blocker
   still `open`/`claimed` → it waits. None takeable → stop and say which tickets or PRs block.
3. Set it `Status: claimed`; if stacking, add `**Stacked on:** PR #<n> (\`<blocker branch>\`)`. Save.
4. Invoke `dev-build <slug> <ticket title>`. It implements via `implementer` (test-first per
   `dev-tdd`), runs `dev-review` as a mandatory gate, loops fixes, runs the repo's full
   gate, and commits — directly (`Status: done`) or through a branch + PR (`Status: review`), as
   the repo's rules decide.
5. Record via §11: `## Open` → `N of M tickets done`, plus any decision the build settled.
6. Stop and hand over (§12). Never take a second ticket in the same session.

Why fresh sessions and not subagents: the orchestrator writes a subagent's brief from its own
context, so stale or abandoned details leak in. A fresh session reads only the files.

## 9. Done

1. Record via §11: drop the `## Open` bullet; outcome under `## Decisions`/`## Findings`,
   linking the commits / PRs.
2. Report: feature, commits, note path. Nothing more.

## 10. Tracker (wayfinding operations)

Wayfinder's tracker is Matt's local markdown tracker (wayfinder's default):
`~/.agents/skills/setup-matt-pocock-skills/issue-tracker-local.md`. Read it there; its layout is
not restated here. When charting, write this line into the map's `## Notes`:
`Tracker: local markdown (issue-tracker-local.md) + /dev §10 overrides.`

Overrides:

- **Build tickets** (after the spec) go in one `.scratch/<slug>/tickets.md` (`dev-tickets`), not
  one file per ticket.
- **Research**: findings go in `.scratch/<slug>/research/<name>.md`, linked from the ticket's
  `## Answer` — no `research/<name>` branch.
- **Local-only**: `.scratch/` is never committed, never `git add -f`'d.

## 11. Vault topic note (via `note`)

Invoke the `note` skill (Skill tool) for every vault write; it owns the vault, the note rules and
the vault commit. Pass what to record:

- each decision + one-line why, with its source (decision ticket path, commit, PR);
- the `## Open` stage line `/dev <Feature>: <stage state>`;
- links: `<repo>/.scratch/<slug>/` (map, spec, tickets), commits / PRs.

The vault holds decisions + why; `.scratch/` holds the detail; the repo holds code. No fact
stored twice.

## 12. Session hand-over

At every stop: everything is already in files (`.scratch/` saved, vault committed by `note`). Hand over per
the global **Fresh sessions** rule; the next-session command is always:

```
/clear
/dev <Feature>
```

## Never

- Start a stage before the previous one is done, or split tickets from an unapproved spec.
- Resolve more than one decision ticket (research excepted) or build more than one ticket per
  session.
- Edit source code from this session — `implementer` does it.
- Skip `dev-review`, or commit on red.
- Keep state only in the transcript.

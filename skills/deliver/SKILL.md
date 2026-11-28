---
name: deliver
description: One entry point for building a feature end to end — plan (wayfinder) → spec → tickets → implement → code review — resuming from files each session. Use when the user types /deliver [feature].
disable-model-invocation: true
---

# /deliver

Drive one feature from loose idea to reviewed, committed code. Stages run in order and **no stage
starts before the previous one is done**:

plan → spec → **user approves spec** → tickets → build (one ticket per session) → done.

`/deliver` is **stateless**: every invocation works out the stage from files (vault + repo), does
that stage's work, and stops at the stage's session boundary. Nothing lives only in the transcript.

Model routing (`rules/model-routing.md`) holds throughout: this session plans and writes docs;
`explorer` explores; `implementer` makes every source-code change.

## 1. Resolve the context

- **Repo** = `git rev-parse --show-toplevel` of the working directory. Repo-specific commands
  (test, lint, types, commit rules) come from that repo's own `CLAUDE.md` / `.claude/rules/`.
- **Vault** by repo location:
  - `~/julo/*` → `~/julo/information/`
  - `~/personal/*` → `~/personal/information/`
  - anywhere else → ask which vault.
  - Vault folder missing → stop and say so. Never create it silently.
- **Feature**: `$ARGUMENTS`, in two spellings — `<Feature>` (Title Case, vault) and `<slug>`
  (kebab-case, repo). Never a Jira key.
  - No argument → list in-progress efforts: `<vault>/Deliver/*/Map.md` not `status: done`, plus
    `<repo>/docs/deliver/*/` with open tickets, plus `## Open` bullets starting `/deliver` in
    topic notes. One → resume it. Several → ask which. None → ask for the idea (new effort).

## 2. Work out the stage

Check top to bottom; the first row that matches is the stage.

| Files say | Stage |
|---|---|
| Nothing exists for this feature | **New** (§3) |
| Topic note `## Open` has `/deliver … small` bullet | **Small**, resume where the bullet says (§4) |
| `Map.md` has open decision tickets, or `## Not yet specified` is non-empty | **Plan** (§5) |
| Map done, no `docs/deliver/<slug>/spec.md` | **Spec** (§6) |
| `spec.md` has `Status: draft` | **Approve** (§6) |
| `spec.md` `Status: approved`, no `tickets.md` | **Tickets** (§7) |
| `tickets.md` has a ticket not `done` | **Build** (§8) |
| Every ticket `done` (after the PR refresh in §8) | **Done** (§9) |

Say the stage in one line before acting ("Plan — 3 open tickets, taking *<name>*").

## 3. New effort

1. Read `~/.claude/skills/wayfinder/SKILL.md` and follow **Chart the map** steps 1–2 only: name
   the destination, then map the frontier breadth-first. (Wayfinder can't be invoked via the
   Skill tool; read and follow it.)
2. **Propose a size** from that outcome; the user confirms or overrides:
   - **small** — no fog, ~1–2 files, fits this session → §4.
   - **big** — anything else → continue wayfinder **Chart the map** steps 3–6 using the vault
     tracker (§10), then stop. Charting is one session's work.

Ask it in the user's question format, e.g. "no fog, change is `orders/services.py` + its test →
**small**."

## 4. Small path (same session, straight through)

Records: **one vault topic note only** (§11). No spec or ticket files in the repo.

1. Write the topic note: decisions + why under `## Decisions`; `## Open` bullet
   `/deliver <Feature>: small — implementing`. Commit the vault.
2. Invoke `deliver-build` with the agreed outcome as the ticket (no `tickets.md`): it records the
   fixed point, implements test-first via `implementer`, runs `deliver-review`, fixes, commits.
3. Update the note: move the outcome from `## Open` into `## Decisions`/`## Findings`, link the
   commit (`<repo>@<sha>`) or the PR URL. Commit the vault. Report the commit/PR and note path.

## 5. Plan stage (big) — one decision ticket per session

1. Read `~/.claude/skills/wayfinder/SKILL.md`; follow **Work through the map** with the vault
   tracker (§10). The map's `## Notes` already points wayfinder at it.
2. Resolve **one** ticket (research tickets excepted, as wayfinder allows). Record the answer,
   update the map, graduate fog. Commit the vault.
3. If no open tickets remain and `## Not yet specified` is empty → set the map `status: done`;
   continue to §6 if budget allows, else stop.
4. Otherwise stop and hand over (§12).

## 6. Spec stage (big)

1. Read `~/.claude/skills/to-spec/SKILL.md` and follow it, with these overrides:
   - Source = the map + the decision tickets it links (zoom as needed); no interview.
   - Publish to `<repo>/docs/deliver/<slug>/spec.md`, not an issue tracker. Header:
     ```
     Status: draft
     Decisions: <vault>/Deliver/<Feature>/Map.md
     ```
   - State **what** gets built. Decision rationale stays in the vault tickets; link them,
     don't copy them.
2. Topic note `## Links` gets the spec path; `## Open` bullet → `spec draft, awaiting approval`.
   Commit the vault.
3. **Ask the user to approve the spec.** Approved → `Status: approved`, continue to §7. Changes
   requested → edit, ask again. Never split tickets from an unapproved spec.

## 7. Tickets stage (big)

1. Invoke `deliver-tickets` with the spec path. It quizzes the user on the breakdown, then writes
   `<repo>/docs/deliver/<slug>/tickets.md` — every ticket with `Status: open`, `Blocked by:`, and
   acceptance criteria; header links back to `spec.md`.
2. Topic note `## Open` bullet → `tickets ready, N open`. Commit the vault.
3. Stop and hand over (§12). Building starts in a fresh session.

## 8. Build stage (big) — one ticket per session

1. Refresh PR tickets: for each `Status: review` ticket, `gh pr view <PR url> --json state` —
   `MERGED` → set `Status: done`; still open → it stays `review`.
2. Pick the **frontier**: first ticket in `tickets.md` that is `open` with every `Blocked by:`
   ticket `done`. None takeable (blocked, claimed, or waiting on an unmerged PR) → stop and say
   which tickets or PRs block.
3. Set it `Status: claimed`, save.
4. Invoke `deliver-build <slug> <ticket title>`. It implements via `implementer` (test-first per
   `deliver-tdd`), runs `deliver-review` as a mandatory gate, loops fixes, runs the repo's full
   gate, and commits — directly (`Status: done`) or through a branch + PR (`Status: review`), as
   the repo's rules decide.
5. Topic note `## Open` bullet → `N of M tickets done`. Commit the vault.
6. Stop and hand over (§12). Never take a second ticket in the same session.

Why fresh sessions and not subagents: the orchestrator writes a subagent's brief from its own
context, so stale or abandoned details leak in. A fresh session reads only the files.

## 9. Done

1. Set the map `status: done` (big path).
2. Topic note: remove the `## Open` bullet; add the outcome under `## Decisions`/`## Findings`,
   linking spec, tickets, and the commits / PRs. Commit the vault.
3. Report: feature, commits, note path. Nothing more.

## 10. Vault tracker (wayfinding operations)

Wayfinder's tracker for `/deliver` maps. When charting, write this line into the map's `## Notes`:
`Tracker: vault layout from the /deliver skill §10 (~/.claude/skills/deliver/SKILL.md).`

- **Folder**: `<vault>/Deliver/<Feature>/`.
- **Map**: `Map.md` — frontmatter `tags: [deliver, …]`, `status: open|done`; body is wayfinder's
  map body (Destination / Notes / Decisions so far / Not yet specified / Out of scope).
- **Ticket**: one file per decision ticket, `NN-<slug>.md`, numbered from `01`. Frontmatter:
  ```
  tags: [deliver, …]
  type: research|prototype|grilling|task
  status: open|claimed|resolved|out-of-scope
  blocked-by: [NN, NN]
  ```
  Body: `# <Ticket title>`, then `## Question`.
- **Links**: Obsidian wikilinks by title — `[[NN-<slug>|<Ticket title>]]`. Refer by name, never
  bare number.
- **Blocking / frontier**: unblocked when every `blocked-by` ticket is `resolved`. Frontier =
  `open` + unblocked; lowest number wins.
- **Claim**: set `status: claimed`, save, before any work.
- **Resolve**: append `## Answer` (dated, with sources), set `status: resolved`, add a gist +
  wikilink to the map's `## Decisions so far`.
- **Research tickets**: the `/research` subagent writes findings into the ticket's `## Answer`,
  not a `research/<name>` branch — the vault is the store.
- **Out of scope**: set `status: out-of-scope`, one line in the map's `## Out of scope`.
- Commit the vault after every write (§11).

## 11. Vault topic note

`<vault>/<Feature>.md`, same rules as `/note` and the vault's own conventions:

- `tags:` frontmatter (reuse existing tags); sections `## Decisions`, `## Findings`, `## Open`,
  `## Links`. Every bullet dated `YYYY-MM-DD` with its source.
- Big path: `## Links` holds `[[Deliver/<Feature>/Map|Map]]` and the repo spec/tickets paths.
- New note → `- Up: [[<Hub>]]` under `## Links`, listed in that hub; create the hub and add it to
  `Index.md` if missing.
- No customer PII, secrets, tokens, or raw query rows. Mark assumptions `(assumed)`.
- Commit: `git -C <vault> add -A && git -C <vault> commit -m "<Feature>: <what changed>"`. Local
  git, no remote; never push.
- No fact stored twice: vault holds decisions and why; repo holds spec, tickets, code. Each links
  to the other.

## 12. Session hand-over

At every stop: everything is already in files (vault committed, repo docs saved). Hand over per
the global **Fresh sessions** rule; the next-session command is always:

```
/clear
/deliver <Feature>
```

## Never

- Start a stage before the previous one is done, or split tickets from an unapproved spec.
- Resolve more than one decision ticket (research excepted) or build more than one ticket per
  session.
- Edit source code from this session — `implementer` does it.
- Skip `deliver-review`, or commit on red.
- Keep state only in the transcript.

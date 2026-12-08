> Historical design record. For current paths, resolve `<information>` using `~/.claude/rules/knowledge-map.md`.

# /dev — design decisions

Status: built (2026-11-28). Not yet run on a real feature.

## Model routing (built)

- Opus 5.5 plans and writes docs/config in the main session; Haiku `explorer` explores; Sonnet 5.5 `implementer` makes every source-code change, even one-line fixes.
- Docs/config stay on Opus: delegating them would make Opus write the content into the prompt anyway, then Sonnet write it again — paying twice.
- Enforced by `hooks/require-sonnet-for-code.sh` (subagent-aware: reads the subagent's own transcript at `<transcript>/subagents/agent-<agent_id>.jsonl`). Source code under `~/.claude/` is gated too; only the scratchpad is exempt.
- Gap: code written via shell (`sed -i`, heredocs) is rule-only.

## Laptop-wide setup (built)

- ai-skills repo is the single store; `~/.claude/{agents,rules,hooks,skills}` hold symlinks into it. Other repos get nothing added.
- Promoted from mini-erp to global: `git-read-autoapprove.py`, `no-cd-guard.py`, git ask/deny rules, `code-reuse`, `context-files`, `shell-and-git` rules, `interface-design`, `shadcn` skills.
- `settings.json` stays local (work-specific auto-mode environment). mini-erp keeps its own allow list and plugins.

## /dev workflow

- Name: `/dev` (development; own skill in ai-skills; `/ship` is taken; editing Matt's `wayfinder` would be overwritten by `npx skills update -g`).
- One entry point per project: plan → spec → tickets (per scope) → implement → code review. No stage starts before the previous one is done.
- Plan stage = Matt's `wayfinder` (planning-only, one decision ticket per session, map + fog + frontier).
- The 4 mini-erp skills (`orchestrate-ticket`, `tdd-mini-erp`, `to-tickets-mini-erp`, `code-review-mini-erp`) are to be removed and replaced by generic, renamed versions.

## Where records live

Superseded 2026-11-29 — see "Scratch + note taker" below. Same for work and personal:

- **Detail** (wayfinder map, decision tickets, research, spec, build tickets) → repo `.scratch/<slug>/`, local-only, never committed.
- **Curated record** → `<vault>/<Feature>.md`: dated decision bullets (choice + one-line why) linking to `.scratch/<slug>/`. The vault note is the final record (no ADRs).
- Vault chosen by repo location: `~/julo/*` → `~/knowledge-base/julo/`; `~/personal/*` → `~/knowledge-base/personal/`.
- **Code** → repo (git).

## Stage skills after planning

- Built from the user's own mini-erp copies, with only the mini-erp-specific lines removed (paths, `uv`/`npm` commands, `tickets.md`, gitlink bump); the method stays (one ticket per repo, mandatory review gate, test-first).
- `dev-` prefix so Matt's same-named global skills can't shadow them: `dev-tickets` (from `to-tickets-mini-erp`), `dev-tdd` (from `tdd-mini-erp`), `dev-review` (from `code-review-mini-erp`), `dev-build` (from `orchestrate-ticket`). Spec stage: Matt's `to-spec` unless decided otherwise.
- Repo-specific commands come from the target repo's own CLAUDE.md / rules.

## Size paths and sessions

- At start, `/dev` proposes **small** or **big** from the planning outcome (e.g. "no fog, ~1–2 files → small"); the user confirms or overrides.
- **Small:** `/dev` runs straight through in the same session — implement via `implementer`, then review.
- **Big:** plan → spec → **user approves the spec** → split into tickets → each ticket in a **brand-new session** (`/clear`, then `/dev`): picks the next ticket, implements via `implementer`, reviews, marks done, stops.
- Why new sessions rather than subagents: subagents don't inherit the chat, but the orchestrator writes their brief from its own context, so stale or abandoned details can leak in and push the implementation the wrong way.
- `/dev` is stateless between sessions: it resumes purely from files (`.scratch/<slug>/` map + spec/ticket statuses).

## Open

- Small path records: **one vault note only** (decisions + why, link to the commit). No spec or ticket files in the repo.
- ~~Vault layout (big work): `<vault>/Dev/<Feature>/` with `Map.md` + decision tickets.~~ Superseded 2026-11-29: map + tickets live in `.scratch/<slug>/`; the vault holds the topic note only.

## Build decisions (2026-11-28)

- `wayfinder` and `to-spec` have `disable-model-invocation: true`, so `/dev` reads their `SKILL.md` and follows it instead of invoking them.
- `dev-*` stage skills are model-invocable (no `disable-model-invocation`) so `/dev` and `dev-build` can call them via Skill.
- `dev-build` takes either `<slug> <ticket title>` (big) or the agreed outcome inline (small, no `tickets.md`).
- Executor is the global `implementer` (not mini-erp's `backend`/`frontend`); repo knowledge comes from the target repo's rules.
- `dev-tdd`: when running as a subagent, the spec's Testing Decisions are the confirmed seams (no user to ask).
- Ticket `Status: open|claimed|done` lives in `tickets.md`; `done` is set in the same commit as the code (no SHA recorded).
- ~~Vault tracker (wayfinder ops) defined in `/dev` §10 with vault ticket files.~~ Superseded 2026-11-29: §10 points to Matt's local tracker + overrides (see below).
- Code-writing persona: ponytail plugin, scoped to `implementer` only via `env.PONYTAIL_SUBAGENT_MATCHER="^implementer$"` in `~/.claude/settings.json`. Main session still gets it at SessionStart; both read one mode, so `/ponytail off` disables it for `implementer` too.
- `dev-review` has a third axis, **Security**: Cloudflare `security-audit` skill in guidance mode on the diff. Confirmed critical/high/medium = hard finding (blocks commit via `dev-build` fix loop).
- Integration mode comes from the target repo's rules: **PR** (branch from fresh `origin/<base>`, push, `gh pr create`, ticket `Status: review` until merged; /dev refreshes via `gh pr view`) or **direct** (commit on current branch). Repo rules that forbid commits outside the target repo win (mini-erp: `tickets.md`/spec stay on disk).
- ai-skills holds only global config. The mini-erp copy that lived in `ai-skills/.claude/` + root (`PRODUCT.md`, `tickets.md`, `CONTEXT-MAP.md`, `docs/agents/`, `mini-erp-backend` gitlink) was an older fork of mini-erp-project and is deleted; the real workspace is `~/personal/mini-erp-project/`.
- mini-erp-project's newer `git-read-autoapprove.py` (escaped-quote fix, `find -delete`/`-exec` guard, `fetch`, `checkout -b`, `stash list|show`, `branch`) promoted to global; project hooks + their `settings.json` wiring removed.
- Global hook keeps `if: Bash(git *)`: git is approved by its explicit subcommand list; non-git commands go through each repo's allow rules. mini-erp dropped `Bash(find:*)` and `Bash(sed:*)` (they let `find -delete` / `sed -i` through unprompted); `find`/`sed` now prompt unless in a git chain the hook approves.
- In-progress state for the small path: topic note `## Open` bullet starting `/dev <Feature>: small`.

## Scratch + note taker (decided + built 2026-11-29)

Storage (work and personal alike):
- Repo `.scratch/<slug>/`: `map.md`, `issues/NN-<slug>.md`, `research/`, `spec.md`, `tickets.md`. Local-only; `.scratch/` in global `~/.config/git/ignore`. No allow rules for `.scratch/`.
- Vault topic note `<vault>/<Feature>.md` = curated decisions + links to `.scratch/<slug>/`. `<vault>/Dev/` and repo `docs/dev/` are dropped. No ADRs.
- Why: work repos already keep maps in untracked `.scratch/` (Matt's convention); in-repo detail needs no permissions and sits beside the code; the vault stays curated, not a transcript.

`/dev` changes:
- §2 stage from `.scratch/<slug>/map.md`; §6/§7 + `dev-tickets`/`dev-build` write `.scratch/<slug>/spec.md` and `tickets.md`.
- §10 = pointer to `~/.agents/skills/setup-matt-pocock-skills/issue-tracker-local.md` (same layout; wayfinder's default) + overrides: build tickets in one `tickets.md`; `.scratch/` local-only. No restated layout.
- §11 invokes `/note` with what to record (decision + why, `## Open` stage line, links); `/note` does the write and the vault commit.

`/note` changes:
- Generalised: vault by repo location (as `/dev` §1). Note rules move from `~/julo/CLAUDE.md` (lines 57–85) into `/note` SKILL.md — one copy.
- `~/julo/CLAUDE.md` keeps only the trigger ("check the topic note before work, update on your own") + pointer to `/note`. New `~/personal/CLAUDE.md` gets the same trigger + pointer.
- Global `settings.json`: `additionalDirectories` + Edit/Write allow for `~/knowledge-base/julo/**` and `~/knowledge-base/personal/**`.

Migration:
- mini-erp: `scratch/` → `.scratch/`; update refs (`.claude/CLAUDE.md`, `rules/*`, `CONTEXT.md`, `GUIDELINE.md`, `docs/agents/issue-tracker.md` keeps repo-only rules, `tickets.md`, `PRODUCT.md`); `settings.json` `scratch/**` → `.scratch/**`; drop the `.git/info/exclude` line.
- `global-skills-layer` → `~/personal/ai-skills/.scratch/global-skills-layer/` (it plans the laptop-wide skill layer, not mini-erp).
- mini-erp-backend `docs/adr/0001-accrual-basis-for-v1.md:23-24` paths → `.scratch/` in the next backend PR.
- Backfill 5 notes in `~/knowledge-base/personal/` (subagents draft, user reviews before commit): Frontend Refactor, Money Decimal, Backend Refactor, PnL Report under hub `Mini ERP`; Global Skills Layer under hub `Claude Setup`. `pnl-report` is live (map 32/34 resolved) — `/dev` resumes it at the plan stage.
- work: 26 `.scratch/` efforts all already have vault notes — no backfill.

Skills cleanup:
- Delete global `obsidian-vault` (Matt's personal skill, WSL path `/mnt/d/...`; overlaps `/note`) via the skills CLI so the lockfile drops it.
- Delete mini-erp `.claude/agents/explore.md` (shadows built-in `Explore`; duplicates global `explorer`).
- `setup-matt-pocock-skills` unchanged (its local tracker already matches).
- All work repos' `.claude/` left as is; nothing promoted to global (incl. their hooks/agents/workflows).

Build notes (2026-11-29):
- `note` skill moved from `~/.claude/skills/note/` into `ai-skills/skills/note/` (symlinked), per the single-store rule.
- Map "done" is derived (no open `issues/` ticket, empty `## Not yet specified`); no map status line.
- Research override in §10: findings in `.scratch/<slug>/research/`, no `research/<name>` branch.
- mini-erp: stale `/deliver` refs renamed to `/dev` in the same pass.

## Pending (next sessions)

- **User to add** global `settings.json` vault `additionalDirectories` + Edit/Write allows (auto-mode classifier blocked Claude; snippet in README Install).
- **Optional:** untrack `.obsidian/workspace.json` in `~/knowledge-base/personal/` (swept in by a parallel session's `add -A`, commit `2edd87a`).
- **Next backend PR:** mini-erp-backend `docs/adr/0001-accrual-basis-for-v1.md:23-24` `scratch/` → `.scratch/`.
- **User to commit:** mini-erp-project outer repo 2026-11-29 changes (`.scratch/` refs, `/dev` rename, `explore.md` removed).
- **User to run:** `rm -r ~/personal/mini-erp-project/information` (stray empty Obsidian vault; auto-mode classifier blocked Claude).
- **User to commit:** mini-erp-project outer repo `.claude/` changes from 2026-11-28 (skills/hooks removed, `/dev` docs, `find`/`sed` allow rules dropped).
- **First real run:** restart Claude Code (ponytail activates; verify `~/.claude/ponytail-modes/` exists), then `/dev <small feature>` in mini-erp-project.

## Next steps (build)

1. ✅ Build `skills/dev/SKILL.md` per this doc (< 500 lines); symlink to `~/.claude/skills/dev`.
2. ✅ Build `dev-tickets`, `dev-tdd`, `dev-review`, `dev-build` from the mini-erp copies in `.claude/skills/`, removing mini-erp parts; symlink each.
3. ✅ Delete the mini-erp skills; update mini-erp `.claude/CLAUDE.md` and `GUIDELINE.md` to point at `/dev`. (First done on the stale ai-skills copy; redone 2026-11-28 in `~/personal/mini-erp-project/`, left uncommitted there — Albert commits the outer repo.)
4. ✅ Tell `wayfinder` (via the map's Notes) to use the vault markdown layout above as its tracker.
5. ✅ Create `~/knowledge-base/personal/` (git init, `Index.md`) for personal repos.
6. ✅ (redone in mini-erp-project) Fix mini-erp `.claude/rules/*` and agents that still reference `.claude/hooks/*.py` (now global in `~/.claude/hooks/`).
7. ✅ Update `README.md` install list (new rules, hooks, skills; Bash hook wiring in `settings.json`).
8. ✅ Commit + push ai-skills (`9b88fcd`). Note: `git rebase` is now globally denied.

# /deliver — design decisions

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

## /deliver workflow

- Name: `/deliver` (own skill in ai-skills; `/ship` is taken; editing Matt's `wayfinder` would be overwritten by `npx skills update -g`).
- One entry point per project: plan → spec → tickets (per scope) → implement → code review. No stage starts before the previous one is done.
- Plan stage = Matt's `wayfinder` (planning-only, one decision ticket per session, map + fog + frontier).
- The 4 mini-erp skills (`orchestrate-ticket`, `tdd-mini-erp`, `to-tickets-mini-erp`, `code-review-mini-erp`) are to be removed and replaced by generic, renamed versions.

## Where records live

- Vault = single source of truth for searchable knowledge. Vault chosen by repo location: `~/julo/*` → `~/julo/information/`; `~/personal/*` → `~/personal/information/` (to create).
- **Decisions** (wayfinder map + decision tickets) → vault.
- **Spec + implementation tickets** → repo `docs/deliver/<feature>/`.
- **Code** → repo (git).
- Each side links to the other; no fact is stored twice.

## Stage skills after planning

- Built from the user's own mini-erp copies, with only the mini-erp-specific lines removed (paths, `uv`/`npm` commands, `tickets.md`, gitlink bump); the method stays (one ticket per repo, mandatory review gate, test-first).
- `deliver-` prefix so Matt's same-named global skills can't shadow them: `deliver-tickets` (from `to-tickets-mini-erp`), `deliver-tdd` (from `tdd-mini-erp`), `deliver-review` (from `code-review-mini-erp`), `deliver-build` (from `orchestrate-ticket`). Spec stage: Matt's `to-spec` unless decided otherwise.
- Repo-specific commands come from the target repo's own CLAUDE.md / rules.

## Size paths and sessions

- At start, `/deliver` proposes **small** or **big** from the planning outcome (e.g. "no fog, ~1–2 files → small"); the user confirms or overrides.
- **Small:** `/deliver` runs straight through in the same session — implement via `implementer`, then review.
- **Big:** plan → spec → **user approves the spec** → split into tickets → each ticket in a **brand-new session** (`/clear`, then `/deliver`): picks the next ticket, implements via `implementer`, reviews, marks done, stops.
- Why new sessions rather than subagents: subagents don't inherit the chat, but the orchestrator writes their brief from its own context, so stale or abandoned details can leak in and push the implementation the wrong way.
- `/deliver` is stateless between sessions: it resumes purely from files (vault map + repo spec/ticket statuses).

## Open

- Small path records: **one vault note only** (decisions + why, link to the commit). No spec or ticket files in the repo.
- Vault layout (big work): `<vault>/Deliver/<Feature>/` holding `Map.md` + one file per decision ticket, plus the usual `<vault>/<Feature>.md` topic note (sections Decisions / Findings / Open / Links, hub + `Index.md` link, as `/note` does) linking to the folder. Small work: topic note only.

## Build decisions (2026-11-28)

- `wayfinder` and `to-spec` have `disable-model-invocation: true`, so `/deliver` reads their `SKILL.md` and follows it instead of invoking them.
- `deliver-*` stage skills are model-invocable (no `disable-model-invocation`) so `/deliver` and `deliver-build` can call them via Skill.
- `deliver-build` takes either `<slug> <ticket title>` (big) or the agreed outcome inline (small, no `tickets.md`).
- Executor is the global `implementer` (not mini-erp's `backend`/`frontend`); repo knowledge comes from the target repo's rules.
- `deliver-tdd`: when running as a subagent, the spec's Testing Decisions are the confirmed seams (no user to ask).
- Ticket `Status: open|claimed|done` lives in `tickets.md`; `done` is set in the same commit as the code (no SHA recorded).
- Vault tracker (wayfinder ops) defined in `/deliver` §10: ticket files `NN-<slug>.md` with YAML `type/status/blocked-by`; research findings go into the ticket's `## Answer`, not a `research/` branch. Step 4 is satisfied by §10 + the Notes line written at chart time.
- Code-writing persona: ponytail plugin, scoped to `implementer` only via `env.PONYTAIL_SUBAGENT_MATCHER="^implementer$"` in `~/.claude/settings.json`. Main session still gets it at SessionStart; both read one mode, so `/ponytail off` disables it for `implementer` too.
- `deliver-review` has a third axis, **Security**: Cloudflare `security-audit` skill in guidance mode on the diff. Confirmed critical/high/medium = hard finding (blocks commit via `deliver-build` fix loop).
- Integration mode comes from the target repo's rules: **PR** (branch from fresh `origin/<base>`, push, `gh pr create`, ticket `Status: review` until merged; /deliver refreshes via `gh pr view`) or **direct** (commit on current branch). Repo rules that forbid commits outside the target repo win (mini-erp: `tickets.md`/spec stay on disk).
- ai-skills holds only global config. The mini-erp copy that lived in `ai-skills/.claude/` + root (`PRODUCT.md`, `tickets.md`, `CONTEXT-MAP.md`, `docs/agents/`, `mini-erp-backend` gitlink) was an older fork of mini-erp-project and is deleted; the real workspace is `~/personal/mini-erp-project/`.
- mini-erp-project's newer `git-read-autoapprove.py` (escaped-quote fix, `find -delete`/`-exec` guard, `fetch`, `checkout -b`, `stash list|show`, `branch`) promoted to global; project hooks + their `settings.json` wiring removed.
- Global hook keeps `if: Bash(git *)`: git is approved by its explicit subcommand list; non-git commands go through each repo's allow rules. mini-erp dropped `Bash(find:*)` and `Bash(sed:*)` (they let `find -delete` / `sed -i` through unprompted); `find`/`sed` now prompt unless in a git chain the hook approves.
- In-progress state for the small path: topic note `## Open` bullet starting `/deliver <Feature>: small`.

## Pending (next sessions)

- **Scratch + note taker (own session):** mini-erp `scratch/` = map of past discussions (old PRDs, wayfinder maps). Decide how it moves into `~/personal/information/`, and add a note taker for the personal vault. Note: global `/note` skill is hardcoded to `~/julo/information/` and `~/julo/CLAUDE.md` rules — needs generalising (vault by repo location, like `/deliver` §1) or a personal twin.
- **User to run:** `rm -r ~/personal/mini-erp-project/information` (stray empty Obsidian vault; auto-mode classifier blocked Claude).
- **User to commit:** mini-erp-project outer repo `.claude/` changes from 2026-11-28 (skills/hooks removed, `/deliver` docs, `find`/`sed` allow rules dropped).
- **First real run:** restart Claude Code (ponytail activates; verify `~/.claude/ponytail-modes/` exists), then `/deliver <small feature>` in mini-erp-project.

## Next steps (build)

1. ✅ Build `skills/deliver/SKILL.md` per this doc (< 500 lines); symlink to `~/.claude/skills/deliver`.
2. ✅ Build `deliver-tickets`, `deliver-tdd`, `deliver-review`, `deliver-build` from the mini-erp copies in `.claude/skills/`, removing mini-erp parts; symlink each.
3. ✅ Delete the mini-erp skills; update mini-erp `.claude/CLAUDE.md` and `GUIDELINE.md` to point at `/deliver`. (First done on the stale ai-skills copy; redone 2026-11-28 in `~/personal/mini-erp-project/`, left uncommitted there — Albert commits the outer repo.)
4. ✅ Tell `wayfinder` (via the map's Notes) to use the vault markdown layout above as its tracker.
5. ✅ Create `~/personal/information/` (git init, `Index.md`) for personal repos.
6. ✅ (redone in mini-erp-project) Fix mini-erp `.claude/rules/*` and agents that still reference `.claude/hooks/*.py` (now global in `~/.claude/hooks/`).
7. ✅ Update `README.md` install list (new rules, hooks, skills; Bash hook wiring in `settings.json`).
8. ✅ Commit + push ai-skills (`9b88fcd`). Note: `git rebase` is now globally denied.

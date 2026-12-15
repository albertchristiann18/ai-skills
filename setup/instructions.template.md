# Global working preferences

`<ai-skills:token>` = `<ai-skills>` (this setup repo; rules, skills and references use this token).

## Preferences

The user's reporting, commit-message and hand-over preferences are in `<ai-skills>/rules/user-preferences.md`; @@PREFS_LOAD@@

## Shared rules

The shared rules are in `<ai-skills>/rules/`. @@RULES_LOAD@@
- `<ai-skills>/rules/code-reuse.md`
- `<ai-skills>/rules/context-files.md`
- `<ai-skills>/rules/error-logging.md`
- `<ai-skills>/rules/knowledge-map.md`
- `<ai-skills>/rules/mistakes.md`
@@REDACTION_RULE@@

## Notes and repositories

For notes, planning and Graphify, resolve `<information>` for the active checkout using `<ai-skills>/rules/knowledge-map.md`.

Apply the repository's guidance as well. When working in a repository, consult @@REPO_FILES@@ Follow path-scoped rules only for their matching files.

## Sessions and skills

To start fresh (new session), @@NEW_SESSION@@. Write user-facing skill invocations and continuation commands as @@SKILL_SYNTAX@@, even when a shared skill shows another syntax.

## Delegate by role

- Keep planning, design, decisions and review of results in the main thread.
- Delegate wide codebase exploration and tracing to the read-only `explorer` agent.
- Source code changes: @@CODE_RULE@@
- Tests, builds, lint and coverage: @@TEST_RULE@@
- Delegate code review (judging a diff) to the read-only `reviewer` agent. @@REVIEW_SCOPE@@
- Standalone documentation, configuration and planning edits: @@DOCS_RULE@@
- Use the shared `dev` workflow when the user invokes it. Skills may name models or tools of another assistant: map them by role (`explorer`, `implementer`, `reviewer`) and use the models under Models below. Where a skill says to delegate every change, test run or review check, the assignments in this file win.
- @@SPAWN_NOTE@@

### Subagent cost

Every subagent round-trip re-reads the whole context, so keep them few.
- @@SPAWN_BRIEF@@
- @@WAIT_RULE@@
- @@SMALL_LOOKUP@@
- Before spawning an explorer, list every question already known and send them in one brief: 3-7 questions on one topic, numbered. Don't batch a question that depends on another's answer; ask it in a follow-up brief.
- Tell the explorer to search in this order and stop at the first step that answers: @@EXPLORER_ORDER@@ Ask for one numbered answer per question, with "not found: <what was searched>" where nothing answered.

## Models

- Main thread (planning and planning decisions): @@MAIN_MODEL@@
- `explorer`: @@EXPLORER_MODEL@@
- `implementer`: @@IMPLEMENTER_MODEL@@
- `reviewer`: @@REVIEWER_MODEL@@
- `writer`: @@WRITER_MODEL@@
- `lookup`: @@LOOKUP_MODEL@@

Use these assignments across all dev stages. If a required model is unavailable, report which stage is blocked.

## Shell and git

Use the shell tool's working directory or an explicit command flag such as `git -C /path/to/repo`. Avoid `cd` and standalone shell variable assignments. Follow @@SHELL_RULE@@, including its completion and publishing approval rule for finalized changes in `ai-skills` or `<information>`.
Obtain approval before `git add`, `git commit` or `git push`. Block `git reset --hard`, `git clean`, `git rebase`, `git branch -D`, `git rm` and `git filter-branch` unless the user explicitly changes the rule. @@GIT_ENFORCEMENT@@

Guard hooks:
@@HOOKS@@

## Context size

Every model call re-sends the whole thread, so a long thread costs more on each step.
- One thread per ticket: when a ticket's PR is opened, or the user moves to an unrelated task, give the hand-over and tell the user to start fresh. Don't resume an old thread for new work.
- Hand over before 150k: @@HANDOVER@@ Run the `session-handover` skill, then tell the user to start fresh with its next command. Don't rely on auto-compaction to keep a thread going.
- @@READ_NARROW@@
- Check Git and PR state once per step: one `git status --short` before committing, and one `gh pr view` after pushing. Don't re-run `git status`, `git diff`, `git log` or `gh` when nothing has changed since the last run.

## Library docs

@@LIBDOCS@@

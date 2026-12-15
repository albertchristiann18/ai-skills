# Global working preferences

At the start of each conversation, read `~/personal/ai-skills/rules/user-preferences.md`
for the user's reporting, commit-message, and handoff preferences (shared with
Claude Code; Claude-only details in `~/.claude/CLAUDE.md` do not apply here). In Codex, use a new thread when the
shared guidance refers to Claude Code's `/clear`. Render user-facing skill
invocations and continuation commands as `$skill-name` in Codex, including when
a shared skill uses slash syntax for Claude Code.

Read the applicable shared rules before doing related work:
- `~/.claude/rules/code-reuse.md`
- `~/.claude/rules/context-files.md`
- `~/.claude/rules/error-logging.md`
- `~/.claude/rules/knowledge-map.md`
- `~/.claude/rules/mistakes.md`
- `~/personal/ai-skills/references/review-redaction.md`

For notes, planning, and Graphify, resolve `<information>` for the active checkout using `~/.claude/rules/knowledge-map.md`.

Apply the repository's guidance as well. When working in a repository that
uses Claude Code instructions, consult its `CLAUDE.md` (including
`.claude/CLAUDE.md`) and the applicable `.claude/rules/` files. Follow
path-scoped rules only for their matching files.

## Delegate by role

- Keep planning, design, decisions, and review of results in the main thread.
- Delegate wide codebase exploration and tracing to the read-only `explorer` agent.
- Make small and medium source-code changes directly in the main thread; it
  runs the same model as `implementer`. Delegate to `implementer` only a big
  multi-file change that would fill the main context, with the plan, exact
  files, and acceptance checks. Review its work before reporting a result.
- Delegate code review (judging a diff) to the read-only `reviewer` agent.
- Keep standalone documentation, configuration, and planning edits in the main thread.
- Use the shared `dev` workflow when the user invokes it. In shared skill
  instructions, map Claude's Agent tool to Codex subagents, Haiku to the
  `explorer` role, Sonnet to the `implementer` role, and the Sonnet `reviewer`
  to the `reviewer` role. Where a shared skill says to delegate every change,
  test run or review check, the assignments below win in Codex.

### Subagent cost

Every subagent round-trip re-reads the whole context, so keep them few.
- Spawn with `fork_turns: "none"` and a self-contained brief; never copy the
  parent conversation into a subagent.
- Wait for a subagent with one long `wait_agent` timeout (several minutes),
  not repeated short checks. Don't call `list_agents` to poll.
- Do a small lookup (one known file, one grep) directly instead of spawning
  an explorer for it. Spawn an explorer only for wide searches or to dig
  through a long failing test/lint run.
- Before spawning an explorer, list every question already known and send
  them in one brief: 3-7 questions on one topic, numbered. Don't batch a
  question that depends on another's answer; ask it in a follow-up brief.
- Tell the explorer to search in this order and stop at the first step that
  answers: notes vault, code graph, source code, then web or Context7. Ask
  for one numbered answer per question, with "not found: <what was searched>"
  where nothing answered.

### Codex models for the shared dev workflow

Use GPT-6.2 Sol (`gpt-6.2-sol`) for planning and planning decisions.
Make source changes, including tests and review fixes, in the main thread;
use the implementer on GPT-6.2 Sol (`gpt-6.2-sol`) only for big multi-file changes. Run test, build, lint, and coverage commands in the main
thread with quiet output (for example `pytest -q`, or piped through `tail`).
Delegate wide read-only exploration, and digging through a long failing run,
to the `explorer` role on GPT-6 Luna (`gpt-6-luna`) with `low` reasoning effort. Use these assignments across all
dev stages.
If the spawn tool takes a model instead of a named role, select the model
explicitly and include the role instructions and task context in the brief.
Run dev-review on the `reviewer` role (GPT-6.2 Sol, `high` reasoning effort).
For a small or medium diff, one reviewer covers all its checks (Standards,
Spec, Security) in one pass and reports them as separate sections. For a big
multi-file diff, run one reviewer per check, as the skill describes.
If a required model is unavailable, report which stage is blocked.

## Shell and Git

Use the shell tool's working directory or an explicit command flag such as
`git -C /path/to/repo`. Avoid `cd` and standalone shell variable assignments.
For finalized changes in `ai-skills` or `<information>`, follow the completion and publishing approval rule in `~/.claude/rules/shell-and-git.md`.
Obtain approval before `git add`, `git commit`, or `git push`. Block
`git reset --hard`, `git clean`, `git rebase`, `git branch -D`, `git rm`,
and `git filter-branch` unless the user explicitly changes the rule.
Use the native Codex sandbox for read-only Git. Avoid broad Git approvals.

## Context size

Every model call re-sends the whole thread, so a long thread costs more on each step.
- One thread per ticket: when a ticket's PR is opened, or the user moves to an
  unrelated task, give the hand-over and tell the user to start a new thread.
  Don't resume an old thread for new work.
- Hand over before 150k: when the thread's context nears 150k tokens (or the
  user types `$session-handover`), run the `session-handover` skill, then tell
  the user to start a new thread with its next command. Don't rely on
  auto-compaction to keep a thread going.
- Read narrowly: find files with `rg -l` (or `rg -n -m 20`) first, then read
  only the needed lines with `sed -n 'A,Bp'` or `nl -ba <file> | sed -n 'A,Bp'`.
  Don't `cat` a whole file or run an uncapped `rg` over a repo; cap long output
  with `head`/`tail`.
- Check Git and PR state once per step: one `git status --short` before
  committing, and one `gh pr view` after pushing. Don't re-run `git status`,
  `git diff`, `git log` or `gh` when nothing has changed since the last run.

For current library or framework documentation, use Context7 when available.

Each kind of work runs on a fixed model. The main session (Opus) plans and orchestrates; it delegates the rest.

| Work | Model | How |
|---|---|---|
| Planning, design, decisions, review of results | Opus 5.5 | main session itself |
| Exploration: file search, reading code, grepping, tracing, gathering context | Haiku | `explorer` subagent |
| Implementation: any source-code create/edit/delete, incl. one-line fixes and writing tests | Sonnet 5.5 | `implementer` subagent |
| Running tests, builds, lint and coverage gates; reporting the output | Haiku | `explorer` subagent |

## Steps

1. Exploration beyond a known single file → spawn `explorer`. Use it instead of the built-in `Explore` agent. Reading one file whose path you already know can be done directly.
   Past incident 2026-12-02: Before running a source search, workbook inspection, or test during a delegated build, route exploration and test execution to the explorer (test execution moved from implementer to explorer, user decision 2026-12-03). Ask the assigned agent for missing evidence instead of repeating its commands in the main session.
   - Exploration includes shell reads: `cat`/`grep`/`find`/`diff`/`ls -R`/`git show` over several files, comparing two folders or repos, surveying what a repo contains. Bash doesn't make it exempt.
   - Main session may read directly only: one known file it is about to edit or quote, or a command's own output (status, test result), or a vault lookup — `grep -ril` for filenames plus up to 2 notes (`rules/knowledge-map.md`, "Vault first").
   - Several unknowns? One `explorer` call with all the questions, not a string of direct reads.
   - Past incident (2026-11-28): the main session read and diffed across ai-skills and mini-erp-project itself on Opus; the user had to point it out.
2. Plan in the main session. Don't delegate planning to a non-Opus agent.
3. Every code change → spawn `implementer` with the plan, exact files, and how to verify. Never edit source code from the main session, however small. A code change means editing, creating, or deleting a source-code file (Python, Go, JS/TS, SQL, shell, and the like) through Edit, Write, NotebookEdit, or a shell command.
4. Docs (`.md`, `.txt`, ...), config, memory, rules, notes and scratchpad files may be written from the main session.
5. Tests: `implementer` writes them; `explorer` runs them (red/green runs, full gate) and returns pass/fail plus the failing output. A red result goes back to `implementer` with that output.
6. Every Agent call shows its model exactly once in the agent panel. Without a `model` parameter, the `description` starts with the model in brackets, e.g. `[sonnet-5.5] Add test to inbox services`, `[haiku] Find inbox callers`. With a `model` parameter, the panel already shows it, so the description has no tag (user decisions 2026-12-07). Enforced by `~/.claude/hooks/require-agent-model-tag.py`.
7. If the session itself is on Sonnet 5.5, it may edit code directly; still use `explorer` for exploration and test runs.

Enforced by `~/.claude/hooks/require-sonnet-for-code.sh` (blocks source-code Edit/Write unless the acting model is Sonnet 5.5).

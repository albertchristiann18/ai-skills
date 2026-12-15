Each kind of work runs on a fixed model. The main session (Opus) plans and orchestrates; it delegates the rest.

| Work | Model | How |
|---|---|---|
| Planning, design, decisions, review of results | Opus 5.5 | main session itself |
| Exploration: file search, reading code, grepping, tracing, gathering context — incl. vault sweeps | Haiku | `explorer` subagent |
| Lookups in connected services: Jira, Confluence, Slack, Metabase, Datadog, BigQuery, Figma, web, library docs; also MCP writes (create, comment, transition, update) after the user approves them in the main session, with the approved write stated in the brief. MCP servers load only in `lookup`, never in the main session or other agents (one exception: `writer` writes Google Docs, user decision 2026-12-15); before briefing `implementer` on code that uses a library, fetch its docs through `lookup` and put them in the brief | Haiku | `lookup` subagent |
| Implementation: any source-code create/edit/delete, incl. one-line fixes and writing tests | Sonnet 5.5 | `implementer` subagent |
| Running tests, builds, lint and coverage gates; reporting the output | Haiku | `explorer` subagent |
| Code review (judging a diff) | Sonnet 5.5, medium effort | `reviewer` subagent, read-only; the context it needs is gathered first by `explorer`, and any test run goes to `explorer` |
| Writing docs: vault notes, mistakes entries, specs, tickets; also Google Docs writes (create, update) through the Google Docs/Drive connector, only after the user approves that exact write in the main session, with the approved write stated in the brief | Sonnet 5.5 | `writer` subagent |

No subagent runs on Opus; code review moved to Sonnet, medium effort (user decision 2026-12-10). Never spawn `general-purpose` (with no `model` it runs on Opus); use the five agents above, whose model is fixed in their definition (user decision 2026-12-08). Each agent has a short `tools` list; only `lookup` keeps every tool, because inherited tool definitions add ~39k tokens to every subagent call (measured 2026-12-10). Enforced by `~/.claude/hooks/require-agent-model-tag.py`, which denies `general-purpose`, `claude` and untyped Agent calls.

## Steps

1. Exploration beyond a known single file → `explorer`, not the built-in `Explore` agent. Reading one file whose path you know can be done directly.
   Past incident 2026-12-02: during a delegated build, a source search, workbook inspection and test run were not routed to the explorer (test execution moved from implementer to explorer, user decision 2026-12-03). Ask the assigned agent for missing evidence instead of repeating its commands in the main session.
   - Shell reads count as exploration: `cat`/`grep`/`find`/`diff`/`ls -R`/`git show` over several files, comparing folders or repos, surveying a repo.
   - Main session may read directly only: one known file it is about to edit or quote, a command's own output (status, test result), or a vault lookup (`grep -ril` for filenames plus up to 2 notes; `rules/knowledge-map.md`, "Vault first").
   - Several unknowns → one `explorer` call with all the questions.
   - Past incident (2026-11-28): the main session read and diffed across ai-skills and mini-erp-project itself on Opus; the user had to point it out.
2. Plan in the main session; never delegate planning to a non-Opus agent.
3. Every code change → `implementer` with the plan, exact files and how to verify. Never edit source code from the main session, however small. A code change = editing, creating or deleting a source-code file (Python, Go, JS/TS, SQL, shell, and the like) via Edit, Write, NotebookEdit or a shell command.
4. Docs (`.md`, `.txt`, ...), config, memory, rules, notes and scratchpad files may be written from the main session.
5. Tests: `implementer` writes them; `explorer` runs them (red/green, full gate) and returns pass/fail plus failing output. Red goes back to `implementer` with that output.
6. The agent panel already shows each subagent's model (e.g. `explorer  (haiku-5-5) Find inbox callers`). Never put a `[model]` tag in the `description` (user decision 2026-12-07). Enforced by `~/.claude/hooks/require-agent-model-tag.py`.
7. If the session itself is on Sonnet 5.5, it may edit code directly; still use `explorer` for exploration and test runs.

Enforced by `~/.claude/hooks/require-sonnet-for-code.sh` (blocks source-code Edit/Write unless the acting model is Sonnet 5.5).

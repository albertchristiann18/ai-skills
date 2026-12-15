Each kind of work runs on a fixed model. The main session (Opus) plans and orchestrates; it delegates the rest.

| Work | Model | How |
|---|---|---|
| Planning, design, decisions, review of results | Opus 5.5 | main session itself |
| Exploration: file search, reading code, grepping, tracing, gathering context, vault sweeps | Haiku | `explorer` |
| Lookups in connected services (Jira, Confluence, Slack, Metabase, Datadog, BigQuery, Figma, web, library docs) and MCP writes the user approved in the main session (approved write stated in the brief). MCP servers load only in `lookup` (exception: `writer` writes Google Docs). Before briefing `implementer` on code using a library, fetch its docs through `lookup` | Haiku | `lookup` |
| Implementation: any source-code create/edit/delete, incl. one-line fixes and tests | Sonnet 5.5 | `implementer` |
| Running tests, builds, lint and coverage gates | Haiku | `explorer` |
| Code review (judging a diff) | Sonnet 5.5, medium effort | `reviewer`, read-only; `explorer` gathers its context and runs its tests |
| Docs: specs, tickets, long or new vault notes; Google Docs writes the user approved (stated in the brief) | Sonnet 5.5 | `writer` |

No subagent runs on Opus. Never spawn `general-purpose` or `claude`; use the five agents above (models fixed in their definitions). Past incidents: `references/mistakes-history.md`.

## Steps

1. Exploration beyond one known file → `explorer`, not built-in `Explore`. Shell reads over several files (`cat`/`grep`/`find`/`diff`/`git show`, comparing folders) count as exploration. Every vault search and code read goes to `explorer` too, and every lookup ("how does X work", "where is X", "what was decided") starts there, before any web or MCP lookup; its read order lives in `agents/explorer.md`. The main session reads only a non-code file it will edit (note, rule, config) and a command's own output. Several unknowns → one `explorer` call. Ask the assigned agent for missing evidence; don't repeat its commands.
2. Plan in the main session; never delegate planning.
3. Every source-code change (Edit, Write, NotebookEdit or shell) → `implementer` with the plan, exact files and how to verify.
4. Small edits to notes, mistakes entries, config, rules and scratchpad files: the main session writes them itself. Specs, tickets and long or new notes → `writer`.
5. Tests: `implementer` writes them; `explorer` runs them and returns pass/fail plus failing output; red goes back to `implementer`.
6. No `[model]` tag in an Agent `description`.
7. A main session on Sonnet 5.5 may edit code directly; still use `explorer` for exploration and test runs.

Hooks enforce 3, 6 and the agent types: `require-agent-model-tag.py`, `require-sonnet-for-code.sh`.

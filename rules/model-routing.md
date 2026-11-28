Each kind of work runs on a fixed model. The main session (Opus) plans and orchestrates; it delegates the rest.

| Work | Model | How |
|---|---|---|
| Planning, design, decisions, review of results | Opus 5.5 | main session itself |
| Exploration: file search, reading code, grepping, tracing, gathering context | Haiku | `explorer` subagent |
| Implementation: any source-code create/edit/delete, incl. one-line fixes | Sonnet 5.5 | `implementer` subagent |

## Steps

1. Exploration beyond a known single file → spawn `explorer`. Use it instead of the built-in `Explore` agent. Reading one file whose path you already know can be done directly.
2. Plan in the main session. Don't delegate planning to a non-Opus agent.
3. Every code change → spawn `implementer` with the plan, exact files, and how to verify. Never edit source code from the main session, however small. A code change means editing, creating, or deleting a source-code file (Python, Go, JS/TS, SQL, shell, and the like) through Edit, Write, NotebookEdit, or a shell command.
4. Docs (`.md`, `.txt`, ...), config, memory, rules, notes and scratchpad files may be written from the main session.
5. If the session itself is on Sonnet 5.5, it may edit code directly; still use `explorer` for exploration.

Enforced by `~/.claude/hooks/require-sonnet-for-code.sh` (blocks source-code Edit/Write unless the acting model is Sonnet 5.5).

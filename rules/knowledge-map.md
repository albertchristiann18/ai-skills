# Where things live

Each kind of information has exactly one home. Never keep a second copy; link to the home.

| What | Home |
|---|---|
| Behaviour rules for Claude, all repos | `~/personal/ai-skills/rules/*.md` (symlinked into `~/.claude/rules/`) |
| Own procedures / workflows | `~/personal/ai-skills/skills/`; third-party skills stay untouched |
| `lookup` agent (holds company MCP servers, so it is private) | `<information>/claude-agents/lookup.md`, symlinked into `~/.claude/agents/`; other agents stay in `~/personal/ai-skills/agents/` |
| Mistakes + what to do instead | `rules/mistakes.md`; repo-specific → `<information>/Mistakes.md` |
| Repo-specific conventions | that repo's `CLAUDE.md` / `.claude/rules/` |
| Topic knowledge: decisions, findings, in-progress state | notes in `<information>/` via `note` |
| Anything Claude would "remember" | the vault, via `note`; auto-memory is off (`autoMemoryEnabled: false`), never write `~/.claude/projects/*/memory/` |
| Planning artifacts | `<information>/development_planning/<scope>/` |
| Graphify artifacts | `<information>/graphify-out/<repo-name>/` |
| Saved UI design decisions (`interface-design`) | `<information>/design_systems/<repo-name>.md` |
| Personal reporting/commit style | `~/.claude/CLAUDE.md` |

`<information>` = the path printed by `~/.local/bin/resolve-information "<checkout-root>"` (outer workspace root for cross-repo work). Fails → report and ask. Before planning or graphify work, or when resolution fails, read `~/personal/ai-skills/references/information-dir.md`.

## Reading

Every lookup ("how does X work", "where is X", "what was decided") starts with `explorer`, before any web or MCP lookup. Explorer reads the vault first, then the repo's graph, then source (`agents/explorer.md`).

## Rules

- **Save on your own, in any repo**: anything decided, confirmed or found goes to its vault note in the same turn. A gap explorer reports → write it back via `note`, incl. the flow as `## Flow`.
- **Code wins on what, the note wins on why.** Disagreement on behaviour → fix the note via `note` and tell the user in one line.
- **After a code change**: have `explorer` find the notes naming the changed components; update stale `## Flow` or findings in the same turn.
- **Company data never enters ai-skills** (public repo): no hosts, repos, services, tables, tickets, people, secrets or PII. Local vault paths are fine.

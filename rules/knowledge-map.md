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

## Vault first

1. **Before any lookup** ("how does X work", "where is X", "what was decided") search the vault before code, web or MCP.
2. **Where**: `<information>` for the active checkout.
3. **How**: `grep -ril "<keyword>" <information> --include='*.md' --exclude-dir=graphify-out`, then read up to 2 matching notes. No hit → `Index.md` and the matching hub. Wider → `explorer`.
4. **Hit** → use it and cite the note. Check it against the code before it drives a change; stale → fix the note.
5. **Code questions** → query the repo's graph in `<information>/graphify-out/` before reading source, even when the file is known (user decision 2026-12-07). Applies to every explorer too.
6. **Miss or partial** → read the source, then write it back via `note` in the same turn, incl. the flow as `## Flow`.

## Rules

- **Save on your own, in any repo**: anything decided, confirmed or found goes to its vault note in the same turn.
- **Code wins on what, the note wins on why.** Disagreement on behaviour → fix the note via `note` and tell the user in one line.
- **After a code change**: `grep -ril` the vault for the changed component's names; update stale `## Flow` or findings in the same turn.
- **Company data never enters ai-skills** (public repo): no hosts, repos, services, tables, tickets, people, secrets or PII. Local vault paths are fine.

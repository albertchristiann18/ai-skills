# Where things live

Each kind of information has exactly one home. Never keep a second copy; link to the home.

| What | Home |
|---|---|
| Behaviour rules for Claude, all repos | `<ai-skills>/rules/*.md` (symlinked into `~/.claude/rules/`) |
| Own procedures / workflows | `<ai-skills>/skills/`; third-party skills stay untouched |
| Agents | `<ai-skills>/agents/` (prompts in `prompts/`, settings in `claude/` and `codex/`), including a generic `lookup`. A private `lookup` with company MCP servers goes in `~/.config/ai-skills/agents/lookup.md` (e.g. a symlink into `<information>`); the installer links it instead of generating the generic one |
| Mistakes + what to do instead | `rules/mistakes.md`; repo-specific → `<information>/Mistakes.md` |
| Repo-specific conventions | that repo's `CLAUDE.md` / `.claude/rules/` |
| Topic knowledge: decisions, findings, in-progress state | notes in `<information>/` via `note` |
| Anything Claude would "remember" | the vault, via `note`; auto-memory is off (`autoMemoryEnabled: false`), never write `~/.claude/projects/*/memory/` |
| Personal reporting/commit style, shared by Claude and Codex | `<ai-skills>/rules/user-preferences.md`; tool-only details in `~/.claude/CLAUDE.md` / `~/.codex/AGENTS.md` |

`<information>` = the path printed by `~/.local/bin/resolve-information "<checkout-root>"` (outer workspace root for cross-repo work). Fails → report and ask. Before planning, graphify or UI-design work, or when resolution fails, read `<ai-skills>/references/information-dir.md` (it holds those homes).

`<ai-skills>` = the folder of this setup repo; it is defined at the top of `~/.claude/CLAUDE.md` / `~/.codex/AGENTS.md`.

## Rules

- **Read first**: before work on a topic, check for its vault note and read it.
- **Save on your own, in any repo**: anything decided, confirmed or found goes to its vault note in the same turn. A gap explorer reports → write it back via `note`, incl. the flow as `## Flow`.
- **Code wins on what, the note wins on why.** Disagreement on behaviour → fix the note via `note` and tell the user in one line.
- **After a code change**: have `explorer` find the notes naming the changed components; update stale `## Flow` or findings in the same turn.
- **Company data never enters ai-skills** (public repo): no hosts, repos, services, tables, tickets, people, secrets or PII. Local vault paths are fine.

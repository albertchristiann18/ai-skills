# Where things live

Each kind of information has exactly one home. Never keep a second copy; link to the home instead.

| What | Home |
|---|---|
| Behaviour rules for Claude, all repos | `~/personal/ai-skills/rules/*.md` (symlinked into `~/.claude/rules/`) |
| Own procedures / workflows | `~/personal/ai-skills/skills/`; third-party skills stay untouched |
| Mistakes (Claude's and the user's) + what to do instead | `rules/mistakes.md`; JULO-specific → `/Users/jtf01644/julo/information/Mistakes.md` |
| Repo-specific conventions | that repo's `CLAUDE.md` / `.claude/rules/` |
| Topic knowledge: decisions, findings, in-progress state | notes vault via the `note` skill — `/Users/jtf01644/personal/information/` or `/Users/jtf01644/julo/information/` |
| Working drafts of one effort | `<repo>/.scratch/<effort>/`, a symlink to `<vault>/plans/<repo>/` so drafts are backed up with the vault |
| Personal reporting/commit style | `~/.claude/CLAUDE.md` |

## Vault first

The vaults are the first place to look and the place every finding ends up, so lookups get faster over time.

1. **Before any lookup** — "how does X work", "where is X", "what was decided", "what's the flow of X", or the first such question in a fresh session — search the vault before code, web or MCP.
2. **Which vault**: cwd under `~/julo` → julo; under `~/personal` → personal; anywhere else → both.
3. **How**: `grep -ril "<keyword>" <vault> --include='*.md'` (filenames only), then read up to 2 matching notes. No hit → skim `Index.md` and the matching hub. Wider than that → `explorer`.
4. **Hit** → use it and cite the note. Before it drives a code change, check it against the code; stale → fix the note.
5. **Miss or partial** → find it elsewhere (explorer, MCP, docs), then write it back via the `note` skill in the same turn — including the flow as `## Flow` — so the next lookup is a vault hit.

## Rules

- **Save on your own, in any repo** (cwd `~` included): anything decided, confirmed or found goes to its vault note in the same turn. Personal work → personal vault; JULO work → julo vault; can't tell → ask the user which.
- **Don't use the auto-memory folder** for instructions, preferences or mistakes: it loads only in one working folder. Use the homes above.
- **Duplicates or conflicts**: the same instruction in two homes, or two that disagree → keep one, replace the other with a link, tell the user. Can't settle it → ask.
- **Code wins on what, the note wins on why.** Note and code disagree on behaviour → the code is right: fix the note via `note` in the same turn and tell the user in one line.
- **Env-specific facts** are labelled by environment per the `note` skill ("Environment").
- **After a code change**: `grep -ril` the vault for the changed component's names; update any note whose `## Flow` or findings describe the old behaviour, in the same turn.
- **Company data never enters ai-skills** (public repo): no hosts, repos, services, tables, tickets, people, secrets or PII. Local vault folder paths are fine.

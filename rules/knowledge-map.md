# Where things live

Each kind of information has exactly one home. Never keep a second copy; link to the home instead.

| What | Home |
|---|---|
| Behaviour rules for Claude, all repos | `~/personal/ai-skills/rules/*.md` (symlinked into `~/.claude/rules/`) |
| Own procedures / workflows | `~/personal/ai-skills/skills/`; third-party skills stay untouched |
| Mistakes (Claude's and the user's) + what to do instead | `rules/mistakes.md`; JULO-specific → `/Users/jtf01644/julo/information/Mistakes.md` |
| Repo-specific conventions | that repo's `CLAUDE.md` / `.claude/rules/` |
| Topic knowledge: decisions, findings, in-progress state | notes vault via the `note` skill — `/Users/jtf01644/personal/information/` or `/Users/jtf01644/julo/information/` |
| Working drafts of one effort | `.scratch/<effort>/` |
| Personal reporting/commit style | `~/.claude/CLAUDE.md` |

## Rules

- **Save on your own, in any repo** (cwd `~` included): anything decided, confirmed or found goes to its vault note in the same turn. Personal work → personal vault; JULO work → julo vault; can't tell → ask the user which.
- **Don't use the auto-memory folder** for instructions, preferences or mistakes: it loads only in one working folder. Use the homes above.
- **Duplicates or conflicts**: the same instruction in two homes, or two that disagree → keep one, replace the other with a link, tell the user. Can't settle it → ask.
- **Company data never enters ai-skills** (public repo).

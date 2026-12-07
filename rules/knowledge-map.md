# Where things live

Each kind of information has exactly one home. Never keep a second copy; link to the home instead.

| What | Home |
|---|---|
| Behaviour rules for Claude, all repos | `~/personal/ai-skills/rules/*.md` (symlinked into `~/.claude/rules/`) |
| Own procedures / workflows | `~/personal/ai-skills/skills/`; third-party skills stay untouched |
| Mistakes (Claude's and the user's) + what to do instead | `rules/mistakes.md`; repo-specific → `<information>/Mistakes.md` |
| Repo-specific conventions | that repo's `CLAUDE.md` / `.claude/rules/` |
| Topic knowledge: decisions, findings, in-progress state | notes in `<information>/` via `note` |
| Planning artifacts | `<information>/development_planning/<scope>/` |
| Graphify artifacts | `<information>/graphify-out/<repo-name>/` |
| Personal reporting/commit style | `~/.claude/CLAUDE.md` |

## Resolve the information directory

`<information>` is the absolute path printed by `~/.local/bin/resolve-information "<checkout-root>"`. Pass the active checkout root, or the outer workspace root for cross-repo work. Routing lives in the machine-local `~/.config/ai-skills/information-roots.json`. Reuse the resolved directory for the task. If it cannot be resolved, report the error and ask for the intended information directory before vault work. In external recipes, `<vault>` means `<information>`.

- Planning directory: `<information>/development_planning/<scope>/`. Use the existing scope slug when resuming. For a new scope whose slug is already used by a different repo, prefix the slug with the repo name. Wayfinder maps, decision tickets, research, specs and build tickets for a scope share this directory.
- Graphify directory: `<information>/graphify-out/<repo-name>/`. Use the checkout basename; for a cross-repo graph use the outer workspace basename. If checkouts have the same name in a vault, qualify the name with their enclosing directory. Use an existing graph's `.graphify_root` to retain its original scan scope.
- Run Graphify from the checkout with `GRAPHIFY_OUT` set to the absolute vault graph directory (e.g. `env GRAPHIFY_OUT="$GRAPHIFY_OUT" graphify query "terms"`; supply the resolved value for this invocation). Give CLI exports that accept `--graph` the central graph path. Put Obsidian exports in the graph directory's `obsidian/` subfolder.
- Read and write these paths directly. Keep them eligible for tracking in the vault; normal approval rules still apply to Git actions. Do not create repository-local `.scratch`, `docs/wayfinder`, or `graphify-out` directories or compatibility links.

## Vault first

The vaults are the first place to look and the place every finding ends up, so lookups get faster over time.

1. **Before any lookup** — "how does X work", "where is X", "what was decided", "what's the flow of X", or the first such question in a fresh session — search the vault before code, web or MCP.
2. **Where to look**: use `<information>` for the active checkout.
3. **How**: `grep -ril "<keyword>" <information> --include='*.md' --exclude-dir=graphify-out` (filenames only), then read up to 2 matching notes. No hit → skim `Index.md` and the matching hub. Wider than that → `explorer`.
4. **Hit** → use it and cite the note. Before it drives a code change, check it against the code; stale → fix the note.
5. **Code questions** → query the repo's graph in `<information>/graphify-out/` before reading source, even when the file is known (user decision 2026-12-07). Applies to the main session and every explorer.
6. **Miss or partial** (vault or graph) → read the source (explorer, MCP, docs), then write it back via the `note` skill in the same turn — including the flow as `## Flow` — so the next lookup is a vault hit.

## Rules

- **Save on your own, in any repo** (cwd `~` included): anything decided, confirmed or found goes to its vault note in the same turn. Use the resolved `<information>` directory for the relevant checkout.
- **Don't use the auto-memory folder** for instructions, preferences or mistakes: it loads only in one working folder. Use the homes above.
- **Duplicates or conflicts**: the same instruction in two homes, or two that disagree → keep one, replace the other with a link, tell the user. Can't settle it → ask.
- **Code wins on what, the note wins on why.** Note and code disagree on behaviour → the code is right: fix the note via `note` in the same turn and tell the user in one line.
- **Env-specific facts** are labelled by environment per the `note` skill ("Environment").
- **After a code change**: `grep -ril` the vault for the changed component's names; update any note whose `## Flow` or findings describe the old behaviour, in the same turn.
- **Company data never enters ai-skills** (public repo): no hosts, repos, services, tables, tickets, people, secrets or PII. Local vault folder paths are fine.

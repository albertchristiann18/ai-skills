# Information directory details

Loaded on demand from `rules/knowledge-map.md`. Not auto-loaded.

## Resolve the information directory

`<information>` is the absolute path printed by `~/.local/bin/resolve-information "<checkout-root>"`. Pass the active checkout root, or the outer workspace root for cross-repo work. Routing lives in the machine-local `~/.config/ai-skills/information-roots.json`. Reuse the resolved directory for the task. If it cannot be resolved, report the error and ask for the intended information directory before vault work. In external recipes, `<vault>` means `<information>`.

- Planning directory: `<information>/development_planning/<scope>/`. Use the existing scope slug when resuming. For a new scope whose slug is already used by a different repo, prefix the slug with the repo name. Wayfinder maps, decision tickets, research, specs and build tickets for a scope share this directory.
- Graphify directory: `<information>/graphify-out/<repo-name>/`. Use the checkout basename; for a cross-repo graph use the outer workspace basename. If checkouts have the same name in a vault, qualify the name with their enclosing directory. Use an existing graph's `.graphify_root` to retain its original scan scope.
- Run Graphify from the checkout with `GRAPHIFY_OUT` set to the absolute vault graph directory (e.g. `env GRAPHIFY_OUT="$GRAPHIFY_OUT" graphify query "terms"`; supply the resolved value for this invocation). Give CLI exports that accept `--graph` the central graph path. Put Obsidian exports in the graph directory's `obsidian/` subfolder.
- Saved UI design decisions (`interface-design`): `<information>/design_systems/<repo-name>.md`.
- Read and write these paths directly. Keep them eligible for tracking in the vault; normal approval rules still apply to Git actions. Do not create repository-local `.scratch`, `docs/wayfinder`, or `graphify-out` directories or compatibility links.

## Other rules

- **Don't use the auto-memory folder** for instructions, preferences or mistakes: it loads only in one working folder. Use the homes in `rules/knowledge-map.md`.
- **Duplicates or conflicts**: the same instruction in two homes, or two that disagree → keep one, replace the other with a link, tell the user. Can't settle it → ask.
- **Env-specific facts** are labelled by environment per the `note` skill ("Environment").

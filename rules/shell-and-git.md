# Shell commands & git (every repo)

**Never `cd`** (hook-blocked); use each tool's directory flag: `git -C <repo>`, `uv run --directory <repo>`, `npm run <script> --prefix <repo>`, `go -C <repo>`, `make -C <repo>`; read files by path.

- Write repo paths literally, never via shell variables (`git -C $R …`): auto-approval can't resolve them. Standalone assignments (`B=<path>; …`) are hook-blocked; env prefixes (`FOO=1 cmd`) pass.
- Hard-blocked git: `reset --hard`, `clean`, `rebase`, `branch -D`, `rm`, `filter-branch`. `commit`, `add`, `push` prompt; read-only git is auto-approved.
- Never accept "don't ask again for `git *`": it auto-approves destructive commands like `git checkout -- <file>`.

## Finalized changes to skills and information

For finalized changes in `ai-skills` or an `<information>` repo, name the repo and exact batch and ask once, at completion: **“Is this done, and may I commit and push these changes?”** Approval covers only that batch. Before pushing, inspect the diff and the outgoing commits; if they include unapproved commits or the upstream diverged, keep local work and report it.

A repo's own `.claude/rules/shell-and-git.md` adds to this rule.

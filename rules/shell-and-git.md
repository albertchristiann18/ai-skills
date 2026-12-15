# Shell commands & git (every repo)

**Never `cd`** (hook-blocked); use each tool's directory flag: `git -C <repo>`, `uv run --directory <repo>`, `npm run <script> --prefix <repo>`, `go -C <repo>`, `make -C <repo>`; read files by path.

- Write repo paths literally, never via shell variables (`git -C $R …`): auto-approval can't resolve them. Standalone assignments (`B=<path>; …`) are hook-blocked; env prefixes (`FOO=1 cmd`) pass.
- Hard-blocked git: `reset --hard`, `clean`, `rebase`, `branch -D`, `rm`, `filter-branch`. Obtain approval before `git add`, `git commit` or `git push`; they prompt; read-only git is auto-approved in Claude (hook); in Codex it runs in the sandbox.
- Never accept "don't ask again for `git *`": it auto-approves destructive commands like `git checkout -- <file>`.
- Before any push: run `git log @{u}..HEAD` alone and review it, check `git merge-base --is-ancestor @{u} HEAD`, then push in a separate command. Unapproved commits or a diverged upstream → keep local work and report it.

## Finalized changes to skills and information

For finalized changes in `ai-skills` or an `<information>` repo, name the repo and exact batch and ask once, at completion: **“Is this done, and may I commit and push these changes?”** Approval covers only that batch.

A repo's own `.claude/rules/shell-and-git.md` adds to this rule.

# Shell commands & git (every repo)

**Never `cd`; use each tool's own directory flag.** `cd` is hard-blocked globally: the `Bash(cd:*)` deny rule plus `~/.claude/hooks/no-cd-guard.py`, which denies a `cd` statement anywhere in a command (leading, mid-chain, or subshell).

- Read files by path: `grep -rn x <repo>/src`, `ls <repo>`, `cat <repo>/file`.
- git: `git -C <repo> <subcommand>`. Never `cd repo && git …` (trips a non-bypassable git-hooks gate).
- Python/uv: `uv run --directory <repo> …`. npm: `npm run <script> --prefix <repo>`. Go: `go -C <repo> test ./...`. make: `make -C <repo>`.
- Write repo paths literally, not via shell variables (`git -C $R …`): a bare `$VAR` can't be resolved statically, so auto-approval fails and it prompts.

## Git permissions (global `settings.json`)

- **Auto-approved:** read-only git (`status`, `log`, `diff`, `show`, `ls-files`, `blame`, …), alone or in read-only chains, via `~/.claude/hooks/git-read-autoapprove.py`.
- **Prompts:** `commit`, `add`, `push`.
- **Hard-blocked:** `reset --hard`, `clean`, `rebase`, `branch -D`, `rm`, `filter-branch`, and `cd`. Standalone shell variable assignments (`B=<path>; … $B`) are blocked by `~/.claude/hooks/no-shell-var-guard.py`; env prefixes (`FOO=1 cmd`) pass.

Never accept "don't ask again for `git *`" — it auto-approves destructive commands not in `deny` (e.g. `git checkout -- <file>`).

A repo may add its own `.claude/rules/shell-and-git.md` with repo-specific paths; that adds to this rule, it doesn't replace it.

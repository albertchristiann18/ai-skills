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

## Finalized changes to skills and information

When a task has finalized changes in `ai-skills` or a resolved `<information>` Git repository, name the repository and the exact batch to publish. Ask once: **“Is this done, and may I commit and push these changes?”** Ask at completion, including when the work was delegated. Save interim work locally.

Wait for approval before staging, committing, or pushing. Approval covers only the stated batch. Inspect the diff and the outgoing commit list against the upstream before pushing. If the push would include unapproved commits, or the upstream has diverged, preserve local work and report the blocker. Follow the existing Git permissions, and report what was committed and pushed.

A repo may add its own `.claude/rules/shell-and-git.md` with repo-specific paths; that adds to this rule, it doesn't replace it.

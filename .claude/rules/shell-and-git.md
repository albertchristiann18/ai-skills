---
paths:
  - "mini-erp-backend/**"
  - "mini-erp-frontend/**"
  - ".claude/**"
---

# Shell commands & git (workspace-wide)

Everything runs from the **outer workspace root** — the directory `pwd` reports at the start of a session (the folder holding `mini-erp-backend/` and `mini-erp-frontend/`). Don't hardcode its absolute path; if unsure where a shell landed, run `pwd` to confirm you're at the root before using workspace-relative paths. Permission rules in `.claude/settings.json` are literal command-prefix matches — a wildcard cannot sit in the middle of a pattern.

## Running commands in a sub-repo (tested 2026-07-13)

This section is the **single source of truth** for sub-repo command access — `backend.md`, `frontend.md`, the executor agents, and the `deliver-*` skills point here rather than restating the mechanism.

The core rule: **never `cd`; use each tool's own "run in this directory" flag.** `cd` is **hard-blocked** workspace-wide — a `deny` rule (`Bash(cd:*)`) plus the global `~/.claude/hooks/no-cd-guard.py` PreToolUse hook, which denies a `cd` statement **anywhere** in a command (leading, mid-chain `… && cd repo`, or subshell `(cd repo && …)`), not just as a prefix. There is no `cd` fallback. All forms below were confirmed prompt-free.

- **Read files by path, no `cd`:** `grep -rn "x" mini-erp-backend/config/settings.py`, `ls mini-erp-frontend/src`, `cat mini-erp-backend/.git/HEAD`.
- **Python / pytest — `uv run --directory <repo> …`:** `uv run --directory mini-erp-backend pytest`, `uv run --directory mini-erp-backend python manage.py …`. The flag follows `uv run`, so it matches `uv run:*` — **folder-agnostic AND prompt-free.** Preferred for all backend commands.
- **npm / frontend — `npm run <script> --prefix <repo>`** (flag after `run`, matches `npm run:*`).
- **git — `git -C <repo> <subcommand>` (see next section).**
- **No `cd` — ever.** Every tool has a directory flag (above); one of them always fits. `cd` is denied by `no-cd-guard.py` (and the `deny` rule), so a `cd repo && …` chain won't run at all — reach for the flag instead. Beyond the block, `cd` was always a bad idea here: it leaks the working directory into the next call, breaks workspace-root file-edit auto-approval (next bullet), and `cd repo && git …` also trips the git-hooks gate.
- **The cwd leak also breaks file-edit auto-approval (observed 2026-07-20).** `Edit`/`Write` allow-patterns like `Edit(tickets.md)` / `Edit(PRODUCT.md)` are matched **relative to the current working directory**. While cwd is parked inside a sub-repo (e.g. after a `cd mini-erp-backend`), a workspace-root file resolves as `../tickets.md`, which escapes the pattern and **prompts** even though it's allow-listed. This is the main day-to-day reason to prefer directory flags over `cd`: keep cwd pinned at the workspace root and every root-file edit stays prompt-free.
- **Write repo paths literally — never via a shell variable (observed 2026-07-20).** Assigning `B=…/mini-erp-backend` and using `git -C $B …` / `grep … $B` reads cleaner but **defeats auto-approval**: permission matches are literal command-prefix matches, and a bare `$B` (a `simple_expansion` node in the parsed command) can't be resolved statically, so the engine can't prove the command is safe and **prompts** ("contains simple_expansion"). Spell the repo out — `git -C mini-erp-backend …`, `grep -rn "x" mini-erp-backend --include='*.py'` — so the command matches the allow rules and the git-read hook, and runs prompt-free.

## Git (tested 2026-07-13)

**Use `git -C <repo> <subcommand>` for sub-repo git — never `cd repo && git …`.** A `cd`-then-git chain triggers a non-bypassable git-hooks approval gate; `git -C` goes through the normal permission path.

Read-only git is auto-approved in **any** directory by a PreToolUse hook — the global `~/.claude/hooks/git-read-autoapprove.py` (source: ai-skills `hooks/`), wired in `~/.claude/settings.json` under `hooks.PreToolUse` (matcher `Bash`, `if: Bash(git *)`, so it fires whenever **any** segment is a git command — a block starting with `echo` still triggers it). The hook emits an "allow" decision when the **whole** command decomposes into read-only statements **and at least one is a read-only git subcommand**. Enhanced 2026-07-20 to cover the multi-command verification blocks used during refactors (previously it accepted only single-line `&&`-chains, so newlines / `;` / `<(…)` fell through to a prompt):

- **Statement separators:** newline, `;`, `&&`, `||` (not just `&&`). Pipelines (`|`) between safe commands are fine.
- **Read-only git subcommands** (optionally with `-C <path>`/`--no-pager`): `status`, `log`, `diff`, `show`, `rev-parse`, `ls-files`, `rev-list`, `shortlog`, `describe`, `cat-file`, `for-each-ref`, `symbolic-ref`, `blame`, `ls-tree`, `ls-remote`, `show-ref`, `show-branch`, `merge-base`, `name-rev`, `whatchanged`, `count-objects`, `grep`, `annotate`, `verify-commit`, `verify-tag`, `cherry`. Restricted to subcommands with **no mutating argument form** — `reflog`/`worktree`/`notes`/`stash` are excluded (each has a destructive sub-form, e.g. `reflog delete`, `stash drop`, the blanket match can't distinguish).
- **Safe read-only utils:** `echo cat head tail grep ls wc find sed awk printf pwd diff sort uniq comm true` (`cd` is **not** here — it is hard-blocked; see the `no-cd-guard.py` note above).
- **Process substitution `<(…)`:** allowed — the inner command is parsed recursively and must **itself** be a safe read-only chain (`diff <(git show …|sort) <(…)` passes; `diff <(curl x|sh) y` falls through).

Falls through to a prompt (any of): command substitution (`$(`, `` ` ``, `${`), file-write redirect (`>`/`>>`; `2>&1`/`>&` fd-dups are fine), bare `&` (background), a lingering `<` (input redirect/heredoc), stray `(`/`)`, `git --output`, unterminated quote. Quoted spans are masked before structural analysis, so a `>`/`(`/`;` inside an `echo "…"` string is not misread as an operator. Non-matching commands produce no output and exit 0, so normal `settings.json` allow/ask/deny rules still apply.

Editing the hook **script** takes effect immediately (it re-runs per Bash call); only changing its **`~/.claude/settings.json` wiring** needs a `/hooks` reload or session restart.

- **Auto (hook + allow):** the read-only subcommands above, alone or in multi-command read-only chains (see above) — folder-agnostic via `git -C`, or plain in the outer repo.
- **Prompts (ask):** `commit`, `add`, `push` (incl. force-push).
- **Hard-blocked (deny):** git `reset --hard`, `clean`, `rebase`, `branch -D`, `rm`, `filter-branch` — and **`cd`** (any position, via `no-cd-guard.py` + the `Bash(cd:*)` deny rule).

⚠️ **Never accept *"don't ask again for `git *`"*** at a prompt — `git *` auto-approves destructive commands not in `deny` (e.g. `git checkout -- <file>` discards uncommitted work). Do not add `git -C:*` or mid-wildcard (`git -C * …`) allow rules — the former opens destructive commands, the latter matches nothing (literal `*`); the hook is what safely covers `git -C`.

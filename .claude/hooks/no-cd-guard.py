#!/usr/bin/env python3
"""PreToolUse hook: hard-block `cd` in Bash commands.

Workspace convention (.claude/rules/shell-and-git.md) forbids `cd`; use each
tool's own directory flag instead — `uv run --directory <repo> …` for Python/
pytest, `git -C <repo> …` for git, `npm run <script> --prefix <repo>` for the
frontend, or just read files by path. This hook emits a "deny" decision when
any statement in the command is a `cd` invocation — anywhere in the chain, not
only as a prefix — so a mid-chain `… && cd repo` is caught as well as a leading
`cd repo && …` and a subshell `(cd repo && …)`.

Safety mechanics:
  - Quoted spans ('…' and "…") are masked to 'X' before structural analysis,
    so a literal `cd` inside an `echo "cd …"` string is not mistaken for the
    command. Unterminated quote → stay silent (fall through).
  - `cd` is matched as a whole command token (`^\s*cd(\s|$)` after splitting on
    statement/pipeline separators and stripping a leading subshell `(`), so
    `cdrom`, `abcd`, and `--cد` do not trip it.

On any parse ambiguity the hook prints nothing and exits 0, so the normal
settings.json allow/ask/deny rules still apply.
"""
import json
import re
import sys
from typing import List, Optional

# Boundaries after which a new simple command begins: newline, ; && || | and a
# subshell-opening ( . A leading ( on the resulting segment is stripped below.
SEP = re.compile(r"\r|\n|;|&&|\|\|?|\(")

CD_CMD = re.compile(r"^\s*\(*\s*cd(\s|$)")


def mask_quotes(s: str) -> Optional[str]:
    """Replace every character inside '…'/\"…\" (and the quotes) with 'X',
    preserving length. Returns None on an unterminated quote."""
    out: List[str] = []
    quote: Optional[str] = None
    for c in s:
        if quote is None:
            if c in ("'", '"'):
                quote = c
                out.append("X")
            else:
                out.append(c)
        else:
            out.append("X")
            if c == quote:
                quote = None
    return None if quote is not None else "".join(out)


def has_cd(command: str) -> bool:
    mask = mask_quotes(command)
    if mask is None:
        return False
    return any(CD_CMD.match(seg) for seg in SEP.split(mask))


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = data.get("tool_input", {}).get("command", "")
    if not isinstance(command, str) or not has_cd(command):
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "`cd` is blocked in this workspace. Use a directory flag "
                "instead: `uv run --directory <repo> …` for Python/pytest, "
                "`git -C <repo> …` for git, `npm run <script> --prefix <repo>` "
                "for the frontend, or read files by path. "
                "See .claude/rules/shell-and-git.md."
            ),
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

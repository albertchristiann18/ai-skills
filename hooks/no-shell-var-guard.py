#!/usr/bin/env python3
"""PreToolUse hook: block standalone shell-variable assignments in Bash commands.

`B=/some/path; uv run --directory $B pytest` defeats permission auto-approval,
because a later `$B` can't be resolved statically, so the user gets prompted.
Write paths and values literally instead.

Denied (any statement, anywhere in the chain, including inside `( … )`):
  - `NAME=value` with no command word after it (only assignments)
  - `export|local|declare|readonly|typeset … NAME=value`
Allowed:
  - a one-command env prefix: `FOO=1 pytest`, `GH_TOKEN="$(gh auth token)" gh pr …`
  - `=` inside arguments, quotes, `$( … )`, comments and heredoc bodies.

Safety mechanics (same shape as no-cd-guard.py):
  - Heredoc bodies are dropped, quoted spans and `$( … )` are masked to 'X',
    comments are cut, then the command is split on statement separators.
  - Unterminated quote → stay silent (fall through).

On any parse ambiguity the hook prints nothing and exits 0, so the normal
settings.json allow/ask/deny rules still apply.
"""
import json
import re
import sys
from typing import List, Optional

# Boundaries after which a new simple command begins.
SEP = re.compile(r"\r|\n|;|&&|&|\|\|?|\(|\)")

ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=")
DECL = {"export", "local", "declare", "readonly", "typeset"}
LEAD = {"do", "then", "else", "{", "!"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
COMMENT = re.compile(r"(^|\s)#[^\n]*")


def drop_heredocs(command: str) -> str:
    """Remove heredoc body lines (and their terminator) so `x=1` in a body is ignored."""
    out: List[str] = []
    delim: Optional[str] = None
    for line in command.split("\n"):
        if delim is not None:
            if line.strip() == delim:
                delim = None
            continue
        out.append(line)
        m = HEREDOC.search(line)
        if m:
            delim = m.group(2)
    return "\n".join(out)


def mask(s: str) -> Optional[str]:
    """Replace '…'/\"…\" spans and $( … ) groups with 'X', preserving length.
    Returns None on an unterminated quote."""
    out: List[str] = []
    quote: Optional[str] = None
    depth = 0
    for i, c in enumerate(s):
        if depth:
            out.append("X")
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
        elif quote is not None:
            out.append("X")
            if c == quote:
                quote = None
        elif c in ("'", '"'):
            quote = c
            out.append("X")
        elif c == "(" and i and s[i - 1] == "$":
            depth = 1
            out.append("X")
        else:
            out.append(c)
    return None if quote is not None else "".join(out)


def is_assignment_only(seg: str) -> bool:
    words = seg.split()
    while words and words[0] in LEAD:
        words.pop(0)
    if not words:
        return False
    if words[0] in DECL:
        return any(ASSIGN.match(w) for w in words[1:] if not w.startswith("-"))
    return all(ASSIGN.match(w) for w in words)


def has_var_assignment(command: str) -> bool:
    text = drop_heredocs(command.replace("\\\n", " "))
    masked = mask(text)
    if masked is None:
        return False
    masked = COMMENT.sub(r"\1", masked)
    return any(is_assignment_only(seg) for seg in SEP.split(masked))


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = data.get("tool_input", {}).get("command", "")
    if not isinstance(command, str) or not has_var_assignment(command):
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Shell variable assignment blocked: write the path or value "
                "literally in each command (a bare $VAR defeats auto-approval). "
                "Use the tool's directory flag (git -C, uv run --directory) and "
                "relative paths from the workspace root."
            ),
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

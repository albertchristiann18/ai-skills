#!/usr/bin/env python3
"""Codex PreToolUse hook: block destructive git commands in Bash commands.

Codex exec-policy `.rules` files cannot match an arbitrary `-C <path>`, so
`git -C /any/repo reset --hard` slips through them. This hook skips git's global
options (`-C <path>`, `-c <kv>`, `--git-dir`, `--work-tree`, `--no-pager`, …)
and judges the real subcommand. Claude Code blocks the same commands through
permission deny rules; this hook is for Codex only.

Blocked: `clean`, `rebase`, `rm`, `filter-branch`; `reset` with `--hard`;
`branch` with `-D` (also inside a combined flag like `-Df`), or a delete flag
(`-d`/`--delete`) together with a force flag (`-f`/`--force`).

Safety mechanics:
  - The command is split into segments on newline, `;`, `&&`, `||` and `|`.
    Quoted spans are masked first, so a `;` or a `git reset --hard` inside an
    `echo "…"` string is neither split on nor mistaken for a command.
  - Each segment is tokenized with shlex (posix); on a tokenize error it falls
    back to str.split. Leading `FOO=1` assignments are skipped.

To block: reason on stderr, exit 2 (Codex treats that as a block). Bad or
missing JSON, other tools, or no match: print nothing, exit 0.
"""
import json
import re
import shlex
import sys
from typing import List, Optional

SEP = re.compile(r"\r|\n|;|&&|\|\|?")
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Global options that consume the next token as their argument.
OPT_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree"}
ALWAYS_BLOCKED = {"clean", "rebase", "rm", "filter-branch"}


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


def segments(command: str) -> List[str]:
    # shortcut: unterminated quote -> split on the raw text, may over-split; fine for a guard
    mask = mask_quotes(command) or command
    parts, start = [], 0
    for m in SEP.finditer(mask):
        parts.append(command[start:m.start()])
        start = m.end()
    parts.append(command[start:])
    return parts


def tokenize(segment: str) -> List[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def blocked(tokens: List[str]) -> Optional[str]:
    """Return the blocked command text for one segment, or None."""
    i = 0
    while i < len(tokens) and ENV_ASSIGN.match(tokens[i]):
        i += 1
    if i >= len(tokens) or tokens[i].lstrip("(").rsplit("/", 1)[-1] != "git":
        return None
    i += 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in OPT_WITH_ARG else 1
    if i >= len(tokens):
        return None
    sub, args = tokens[i], tokens[i + 1:]
    if sub in ALWAYS_BLOCKED:
        return "git " + sub
    if sub == "reset" and "--hard" in args:
        return "git reset --hard"
    if sub == "branch":
        short = [a[1:] for a in args if a.startswith("-") and not a.startswith("--")]
        has = lambda letter, long: long in args or any(letter in s for s in short)
        # -D, or a delete flag (-d/--delete) together with a force flag (-f/--force)
        if any("D" in s for s in short) or (has("d", "--delete") and has("f", "--force")):
            return "git branch -D"
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(data, dict) or data.get("tool_name") != "Bash":
        return 0
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0
    command = tool_input.get("command")
    if isinstance(command, list):
        command = " ".join(shlex.quote(str(a)) for a in command)
    if not isinstance(command, str):
        return 0
    for seg in segments(command):
        hit = blocked(tokenize(seg))
        if hit:
            sys.stderr.write(
                "Blocked `%s`: the user's rule forbids destructive git commands "
                "(clean, rebase, rm, filter-branch, reset --hard, branch -D) "
                "unless they explicitly change the rule.\n" % hit
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""PreToolUse hook: auto-approve read-only git + safe-util chains.

Emits an "allow" decision when the whole Bash command decomposes into
statements that are each either a read-only git command or a safe read-only
shell utility, AND at least one segment is a read-only git invocation.

What is allowed:
  - Statement separators: newline, ;, &&, || (order/joiner is irrelevant for
    read-only commands).
  - Pipelines (|) between safe commands, e.g. `git diff … | head -20`.
  - Read-only git (optionally with -C <path> / --no-pager).
  - Safe read-only utils: echo cat head tail grep ls wc find sed awk printf
    pwd diff sort uniq comm true. (`cd` is NOT here — hard-blocked by
    no-cd-guard.py.)
  - Process substitution `<(…)` — the inner command is parsed recursively and
    must itself be a safe read-only chain, so `diff <(git show …|sort) <(…)`
    is fine but `diff <(curl x|sh) y` is not.

Safety mechanics:
  - Quoted spans ('…' and "…") are masked to 'X' before any structural
    analysis, so a `>` / `(` / `;` inside an echo string is not mistaken for
    an operator. Unterminated quote → reject.
  - Forbidden anywhere (outside quotes): command substitution ($( or backtick
    or ${ ), file-write redirect (> / >>, but not 2>&1 / >& fd dups), bare &
    (background), a lingering < (input redirect / heredoc), stray ( ), and
    git --output (which writes a file).

Anything that doesn't match produces no output and exits 0, so normal
settings.json allow/ask/deny rules still apply.
"""
import json
import re
import sys
from typing import List, Optional, Tuple

READ_SUBCOMMANDS = (
    "status", "log", "diff", "show", "rev-parse", "ls-files",
    "rev-list", "shortlog", "describe", "cat-file", "for-each-ref",
    "symbolic-ref", "blame",
    # Added 2026-07-20 — purely read-only, no mutating argument form, so a
    # blanket `<sub>(\s.*)?` match stays safe. Deliberately NOT added:
    # reflog / worktree / notes / stash (each has a destructive sub-form:
    # reflog delete, worktree remove, notes remove, stash drop).
    "ls-tree", "ls-remote", "show-ref", "show-branch", "merge-base",
    "name-rev", "whatchanged", "count-objects", "grep", "annotate",
    "verify-commit", "verify-tag", "cherry",
)

SAFE_GIT = re.compile(
    r"^git(\s+(--no-pager|-C\s+\S+))*\s+(" + "|".join(READ_SUBCOMMANDS) + r")(\s.*)?$"
)

# Read-only utilities. Added 2026-07-20: diff sort uniq comm true — needed
# for verification blocks (diff <(a) <(b), `… | sort | uniq`, `… || true`).
# `cd` deliberately removed 2026-07-20: it is hard-blocked workspace-wide by
# no-cd-guard.py, so it must not appear here as "safe".
SAFE_UTILS = re.compile(
    r"^(echo|cat|head|tail|grep|ls|wc|find|sed|awk|printf|pwd|diff|sort|uniq|comm|true)(\s.*)?$"
)

# Matches a file-writing redirect: > or >> NOT part of 2>&1 / 1>&2 / >& fd dup.
WRITE_REDIRECT = re.compile(r"(?<![&\d])>{1,2}(?![&])")

# Statement separators (a single | is NOT one — that's a pipeline).
STATEMENT_SEP = re.compile(r"\r|\n|;|&&|\|\|")

# Bare & (background operator); allow && joiner and >&/N& fd dup.
BARE_AMP = re.compile(r"(?<![&>])&(?!&)")


def mask_quotes(s: str) -> Optional[str]:
    """Replace every character inside '…' / "…" (and the quotes) with 'X',
    preserving length so indices line up. Returns None on unterminated quote."""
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
    if quote is not None:
        return None
    return "".join(out)


def extract_procsubs(orig: str, mask: str) -> Optional[Tuple[str, List[str]]]:
    """Replace each `<(…)` with a ' __PS__ ' placeholder in the mask; return
    (new_mask, [inner_command_strings]) using the ORIGINAL text for inners so
    they can be verified recursively. Returns None on `>(` write-procsub or an
    unbalanced paren."""
    if ">(" in mask:
        return None
    inners: List[str] = []
    out: List[str] = []
    i, n = 0, len(mask)
    while i < n:
        if mask[i] == "<" and i + 1 < n and mask[i + 1] == "(":
            depth, j = 0, i + 1
            while j < n:
                if mask[j] == "(":
                    depth += 1
                elif mask[j] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j >= n or depth != 0:
                return None
            inners.append(orig[i + 2:j])
            out.append(" __PS__ ")
            i = j + 1
        else:
            out.append(mask[i])
            i += 1
    return "".join(out), inners


def is_safe(command: str) -> Tuple[bool, bool]:
    """Return (is_safe, has_git_read) for a command string."""
    cmd = command.strip()
    if not cmd:
        return False, False

    mask = mask_quotes(cmd)
    if mask is None:
        return False, False
    if "`" in mask or "$(" in mask or "${" in mask:
        return False, False
    if "--output" in mask:
        return False, False

    extracted = extract_procsubs(cmd, mask)
    if extracted is None:
        return False, False
    mask2, inners = extracted

    has_git = False
    for inner in inners:
        safe, git = is_safe(inner)
        if not safe:
            return False, False
        has_git = has_git or git

    if WRITE_REDIRECT.search(mask2):
        return False, False
    if "<" in mask2 or "(" in mask2 or ")" in mask2:
        return False, False
    if BARE_AMP.search(mask2):
        return False, False

    for statement in STATEMENT_SEP.split(mask2):
        statement = statement.strip()
        if not statement:
            continue
        for part in (p.strip() for p in statement.split("|")):
            if not part:
                return False, False
            if SAFE_GIT.match(part):
                has_git = True
            elif SAFE_UTILS.match(part):
                continue
            else:
                return False, False

    return True, has_git


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = data.get("tool_input", {}).get("command", "")
    if not isinstance(command, str):
        return 0
    safe, has_git = is_safe(command)
    if not (safe and has_git):
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": "read-only git + safe utils (auto-approved by git-read-autoapprove hook)",
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""PreToolUse hook: enforce the commit-message format on `git commit`.

Global preference (<ai-skills>/rules/user-preferences.md, "Commit messages"): subject line, blank
line, then bullets only; never an AI attribution trailer. This hook emits a
"deny" decision for a Bash `git commit` (also `git -C <path> commit`) when:
  1. the command text contains a `Co-Authored-By:` trailer or a "Generated with
     [Claude" attribution (applied to the raw command, so it
     also works when the message cannot be parsed, e.g. `-F file`);
  2. the parsed message body (lines after the subject) has a non-empty line
     that does not start with "- " (a prose paragraph).

The message is parsed from `-m "..."` / `-m '...'` (several allowed),
`--message=...`, and the heredoc form `-m "$(cat <<'EOF' ... EOF)"`. If no
message can be parsed, rule 2 is skipped.

On malformed stdin or any exception the hook prints nothing and exits 0
(fail open), so the normal settings.json allow/ask/deny rules still apply.
"""
import json
import re
import shlex
import sys
from typing import List, Optional

GIT_COMMIT = re.compile(r"\bgit(?:\s+-[Cc]\s+\S+)*\s+commit\b")

HEREDOC_MSG = re.compile(
    r"(?:-[a-zA-Z]*m|--message)(?:=|\s*)[\"']?\$\(\s*cat\s*<<-?\s*(['\"]?)(\w+)\1[ \t]*\n(.*?)\n[ \t]*\2\b",
    re.DOTALL,
)
QUOTED_MSG = re.compile(
    r"(?:-[a-zA-Z]*m|--message)(?:=|\s+)(\"(?:\\.|[^\"\\])*\"|'[^']*')",
    re.DOTALL,
)

ATTRIBUTION = re.compile(r"co-authored-by:|generated with \[claude", re.IGNORECASE)

FORMAT = (
    "Commit format: subject line, blank line, then bullets only. One short "
    "bullet per change (under ~60 chars), saying what changed, not why. No "
    "prose, rationale or closing notes. Never add Co-Authored-By or any AI "
    "attribution trailer."
)
EXAMPLE = (
    "[TICKET-123] rename x and widen its schema\n\n"
    "- migration 0031: a -> b\n"
    "- b becomes nullable\n"
    "- down reverses the rename only"
)


def parse_message(command: str) -> Optional[str]:
    m = HEREDOC_MSG.search(command)
    if m:
        return m.group(3)
    parts: List[str] = []
    for q in QUOTED_MSG.finditer(command):
        raw = q.group(1)
        body = raw[1:-1]
        if raw[0] == '"':
            body = re.sub(r"\\([\"\\$`])", r"\1", body)
        parts.append(body)
    return "\n\n".join(parts) if parts else None


def prose_in_body(message: str) -> bool:
    lines = message.strip("\n").split("\n")
    return any(line.strip() and not line.lstrip().startswith("- ") for line in lines[1:])


def main() -> int:
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or data.get("tool_name") != "Bash":
            return 0
        tool_input = data.get("tool_input")
        command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
        if isinstance(command, list):  # Codex may send argv
            command = " ".join(shlex.quote(str(a)) for a in command)
        if not isinstance(command, str) or not GIT_COMMIT.search(command):
            return 0
        bad = bool(ATTRIBUTION.search(command))
        if not bad:
            message = parse_message(command)
            bad = message is not None and prose_in_body(message)
        if bad:
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": FORMAT + "\n\nExample:\n" + EXAMPLE,
                }
            }))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

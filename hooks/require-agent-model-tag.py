#!/usr/bin/env python3
"""PreToolUse hook: forbid a `[model]` tag in an Agent call's description.

Rule (~/.claude/rules/model-routing.md step 6): the Claude Code agent panel
always shows the subagent's model (e.g. `(haiku-5-5)`), with or without the
`model` parameter, so a description starting with `[haiku] ...` only
duplicates it. Such a description is denied; everything else is allowed
(the `model` parameter no longer matters). Fork included.

On malformed stdin the hook prints nothing and exits 0 (fail open).
"""
import json
import re
import sys

TAG = re.compile(r"^\[[A-Za-z0-9][A-Za-z0-9.\-]*\] \S")

REASON = (
    "The agent panel already shows the model; drop the [tag] from the "
    "description. See ~/.claude/rules/model-routing.md step 6."
)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(data, dict) or data.get("tool_name") != "Agent":
        return 0
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0
    description = tool_input.get("description", "")
    if not (isinstance(description, str) and TAG.match(description)):
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

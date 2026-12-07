#!/usr/bin/env python3
"""PreToolUse hook: block an Agent call whose description lacks a model tag.

Rule (~/.claude/rules/model-routing.md step 6): every Agent `description`
starts with the subagent's model in square brackets, e.g. `[haiku] Find
callers`, so the agent panel shows the model. Always required, fork included.

On malformed stdin the hook prints nothing and exits 0 (fail open).
"""
import json
import re
import sys

TAG = re.compile(r"^\[[A-Za-z0-9][A-Za-z0-9.\-]*\] \S")


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(data, dict) or data.get("tool_name") != "Agent":
        return 0
    tool_input = data.get("tool_input")
    description = tool_input.get("description", "") if isinstance(tool_input, dict) else ""
    if isinstance(description, str) and TAG.match(description):
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Agent description must start with the subagent's model in "
                "brackets, e.g. \"[haiku] Find inbox callers\" or "
                "\"[sonnet-5.5] Add test\". "
                "See ~/.claude/rules/model-routing.md step 6."
            ),
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

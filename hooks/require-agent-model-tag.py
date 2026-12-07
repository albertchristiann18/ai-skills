#!/usr/bin/env python3
"""PreToolUse hook: require an Agent call to show its model, exactly once.

Rule (~/.claude/rules/model-routing.md step 6): the subagent's model must be
visible in the agent panel. Either pass the `model` parameter (the panel shows
it) or start the `description` with the model in square brackets, e.g.
`[haiku] Find callers`. Passing both is denied (duplicate). Fork included.

On malformed stdin the hook prints nothing and exits 0 (fail open).
"""
import json
import re
import sys

TAG = re.compile(r"^\[[A-Za-z0-9][A-Za-z0-9.\-]*\] \S")

NO_MODEL = (
    "Agent description must start with the subagent's model in brackets, "
    "e.g. \"[haiku] Find inbox callers\", unless you pass the model parameter. "
    "See ~/.claude/rules/model-routing.md step 6."
)
BOTH = (
    "The model parameter is set, so the agent panel already shows the model; "
    "drop the [tag] from the description. "
    "See ~/.claude/rules/model-routing.md step 6."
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
        tool_input = {}
    description = tool_input.get("description", "")
    model = tool_input.get("model")
    has_tag = isinstance(description, str) and bool(TAG.match(description))
    has_model = isinstance(model, str) and bool(model)
    if has_model == has_tag and has_model:
        reason = BOTH
    elif not has_model and not has_tag:
        reason = NO_MODEL
    else:
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

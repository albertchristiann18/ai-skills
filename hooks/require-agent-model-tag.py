#!/usr/bin/env python3
"""PreToolUse hook for Agent calls: forbid a `[model]` tag in the description,
and forbid catch-all agents (subagent_type missing/empty, `general-purpose`
or `claude`, case-insensitive) so nothing silently runs on the main Opus model.

Rule (~/.claude/rules/model-routing.md (the 'No [model] tag' bullet)): the Claude Code agent panel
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
    "description. See ~/.claude/rules/model-routing.md (the 'No [model] tag' bullet)."
)

# Missing/empty subagent_type also means a catch-all agent (checked in main).
CATCH_ALL = {"", "general-purpose", "claude"}
CATCH_ALL_REASON = (
    "General-purpose/catch-all agents are blocked: they inherit the main "
    "session's Opus model. Use `explorer` (Haiku) to read, search, or run "
    "tests/builds; `implementer` (Sonnet) to change code; `reviewer` (Sonnet) "
    "for code review; `writer` (Sonnet) to write docs, notes or files (also "
    "for skills like graphify that ask for general-purpose to write files). "
    "See ~/.claude/rules/model-routing.md."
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
    if isinstance(description, str) and TAG.match(description):
        return deny(REASON)
    subagent_type = tool_input.get("subagent_type")
    if not isinstance(subagent_type, str) or subagent_type.strip().lower() in CATCH_ALL:
        return deny(CATCH_ALL_REASON)
    return 0


def deny(reason: str) -> int:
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

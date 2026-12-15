#!/usr/bin/env python3
"""Self-check for require-agent-model-tag.py. Run: python3 test_require_agent_model_tag.py"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "require-agent-model-tag.py")
REASON = (
    "The agent panel already shows the model; drop the [tag] from the "
    "description. See ~/.claude/rules/model-routing.md (the 'No [model] tag' bullet)."
)


def run(stdin: str) -> str:
    return subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True, check=True).stdout


def agent(description, **extra):
    # subagent_type defaults to an allowed one so the model-tag checks stay isolated
    return json.dumps({"tool_name": "Agent", "tool_input": {"description": description, "subagent_type": "explorer", **extra}})


def reason(stdin: str) -> str:
    out = json.loads(run(stdin))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


# tagged: denied, with and without the model parameter
for tagged in ("[haiku] Find callers", "[sonnet-5.5] Add test", "[opus] Plan"):
    assert reason(agent(tagged)) == REASON, tagged
    assert reason(agent(tagged, model="haiku")) == REASON, tagged
assert reason(agent("[haiku] Find x", subagent_type="fork")) == REASON

# untagged: allowed, with and without the model parameter, incl. empty/missing description
for ok in ("Find callers", "[haiku]Find", "[haiku] ", "[] Find x", "[.x] Find x", " [haiku] Find x", ""):
    assert run(agent(ok)) == "", ok
    assert run(agent(ok, model="haiku")) == "", ok

# catch-all agents: denied when subagent_type is missing, empty, general-purpose or claude (any case)
CATCH_ALL_REASON = reason(json.dumps({"tool_name": "Agent", "tool_input": {"description": "x"}}))
assert "explorer" in CATCH_ALL_REASON and "model-routing.md" in CATCH_ALL_REASON
for bad in ({}, {"model": "haiku"}, {"subagent_type": ""}, {"subagent_type": "general-purpose"},
            {"subagent_type": "Claude"}, {"subagent_type": "General-Purpose"}, {"subagent_type": None}):
    assert reason(json.dumps({"tool_name": "Agent", "tool_input": bad})) == CATCH_ALL_REASON, bad
# tag reason wins when both apply
assert reason(json.dumps({"tool_name": "Agent", "tool_input": {"description": "[haiku] x"}})) == REASON
for good in ("explorer", "fork", "implementer", "reviewer", "writer", "claude-code-guide", "web-fetch",
             "Explore", "Plan", "statusline-setup"):
    assert run(json.dumps({"tool_name": "Agent", "tool_input": {"subagent_type": good}})) == "", good

# non-Agent tools and bad stdin are ignored
assert run(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})) == ""
assert run(json.dumps({"tool_name": "Bash", "tool_input": {"description": "[haiku] x"}})) == ""
assert run("") == ""
assert run("not json") == ""
print("ok")

#!/usr/bin/env python3
"""Self-check for require-agent-model-tag.py. Run: python3 test_require_agent_model_tag.py"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "require-agent-model-tag.py")
REASON = (
    "The agent panel already shows the model; drop the [tag] from the "
    "description. See ~/.claude/rules/model-routing.md step 6."
)


def run(stdin: str) -> str:
    return subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True, check=True).stdout


def agent(description, **extra):
    return json.dumps({"tool_name": "Agent", "tool_input": {"description": description, **extra}})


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
assert run(json.dumps({"tool_name": "Agent", "tool_input": {"model": "haiku"}})) == ""
assert run(json.dumps({"tool_name": "Agent", "tool_input": {}})) == ""

# non-Agent tools and bad stdin are ignored
assert run(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})) == ""
assert run(json.dumps({"tool_name": "Bash", "tool_input": {"description": "[haiku] x"}})) == ""
assert run("") == ""
assert run("not json") == ""
print("ok")

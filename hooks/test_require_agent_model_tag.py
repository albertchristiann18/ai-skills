#!/usr/bin/env python3
"""Self-check for require-agent-model-tag.py. Run: python3 test_require_agent_model_tag.py"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "require-agent-model-tag.py")


def run(stdin: str) -> str:
    return subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True, check=True).stdout


def agent(description, **extra):
    return json.dumps({"tool_name": "Agent", "tool_input": {"description": description, **extra}})


def reason(stdin: str) -> str:
    out = json.loads(run(stdin))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


# tag only: allowed
for ok in ("[haiku] Find callers", "[sonnet-5.5] Add test", "[opus] Plan"):
    assert run(agent(ok)) == "", ok

# model only: allowed (untagged description, incl. empty/missing)
assert run(agent("Find callers", model="haiku")) == ""
assert run(agent("", model="haiku")) == ""
assert run(json.dumps({"tool_name": "Agent", "tool_input": {"model": "haiku"}})) == ""

# neither: denied with the "unless you pass the model parameter" reason
for bad in ("Find callers", "[haiku]Find", "[haiku] ", "[] Find x", "[.x] Find x", " [haiku] Find x", ""):
    assert "unless you pass the model parameter" in reason(agent(bad)), bad
assert "unless you pass the model parameter" in reason(json.dumps({"tool_name": "Agent", "tool_input": {}}))
# empty / non-string model counts as no model
assert "unless you pass the model parameter" in reason(agent("Find x", model=""))
assert "unless you pass the model parameter" in reason(agent("Find x", model=None))
# fork is not exempt
assert "unless you pass the model parameter" in reason(agent("Find x", subagent_type="fork"))

# both: denied with the "drop the [tag]" reason
assert "drop the [tag]" in reason(agent("[haiku] Find callers", model="haiku"))

# non-Agent tools and bad stdin are ignored
assert run(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})) == ""
assert run("") == ""
assert run("not json") == ""
print("ok")

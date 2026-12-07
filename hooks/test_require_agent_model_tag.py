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


for ok in ("[haiku] Find callers", "[sonnet-5.5] Add test", "[opus] Plan"):
    assert run(agent(ok)) == "", ok

for bad in ("Find callers", "[haiku]Find", "[haiku] ", "[] Find x", "[.x] Find x", " [haiku] Find x", ""):
    out = json.loads(run(agent(bad)))
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny", bad

# fork is not exempt
assert json.loads(run(agent("Find x", subagent_type="fork")))["hookSpecificOutput"]["permissionDecision"] == "deny"
# missing description is denied
assert "deny" in run(json.dumps({"tool_name": "Agent", "tool_input": {}}))

assert run(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})) == ""
assert run("") == ""
assert run("not json") == ""
print("ok")

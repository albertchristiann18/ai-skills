#!/usr/bin/env python3
"""Self-check for no-destructive-git-guard.py. Run: python3 test_no_destructive_git_guard.py"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-destructive-git-guard.py")


def run(stdin: str):
    p = subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def bash(command):
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


BLOCK = (
    "git -C /tmp/x reset --hard",
    "git --no-pager -C /a rebase main",
    "git clean -fd",
    "git -C /a branch -D foo",
    "git status && git -C /b rm file",
    "FOO=1 git filter-branch",
    "git branch -Df foo",
    "git branch --delete --force foo",
    "git branch -d -f foo",
    "git branch --delete -f foo",
    "git -c core.pager=cat --git-dir /g reset --hard HEAD~1",
)
for cmd in BLOCK:
    code, out, err = run(bash(cmd))
    assert code == 2 and out == "" and "forbids" in err, (cmd, code, out, err)

# argv-list form
code, out, err = run(json.dumps({"tool_name": "Bash", "tool_input": {"command": ["git", "-C", "/a", "clean", "-fd"]}}))
assert code == 2 and "forbids" in err, ("argv list", code, out, err)

PASS = (
    "git -C /a status",
    "git reset --soft HEAD~1",
    "git branch -d foo",
    'echo "git reset --hard"',
    'echo "a; git clean -fd"',
    "ls",
)
for cmd in PASS:
    assert run(bash(cmd)) == (0, "", ""), cmd

assert run(json.dumps({"tool_name": "Read", "tool_input": {"command": "git clean -fd"}})) == (0, "", "")
assert run("not json") == (0, "", "")
assert run("") == (0, "", "")
print("ok")

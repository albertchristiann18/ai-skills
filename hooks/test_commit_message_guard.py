#!/usr/bin/env python3
"""Self-check for commit-message-guard.py. Run: python3 test_commit_message_guard.py"""
import json
import os
import subprocess
import sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "commit-message-guard.py")


def run(stdin: str) -> str:
    return subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True, check=True).stdout


def bash(command: str, tool: str = "Bash") -> str:
    return json.dumps({"tool_name": tool, "tool_input": {"command": command}})


HEREDOC_BAD = (
    "git commit -m \"$(cat <<'EOF'\n[T-1] add x\n\n- add x\n\n"
    "Co-Authored-By: Someone <a@b.c>\nEOF\n)\""
)
HEREDOC_GOOD = "git commit -m \"$(cat <<'EOF'\n[T-1] add x\n\n- add x\n- drop y\nEOF\n)\""

CASES = [
    # (name, stdin, expect_deny)
    ("good bullets", bash('git commit -m "[T-1] add x\n\n- add x\n- drop y"'), False),
    ("good heredoc", bash(HEREDOC_GOOD), False),
    ("subject only", bash('git commit -m "[T-1] add x"'), False),
    ("non-commit git", bash("git status"), False),
    ("non-Bash tool", bash('git commit -m "x\n\nprose"', tool="Write"), False),
    ("-F file", bash("git commit -F msg.txt"), False),
    ("bullet mentions Claude Code", bash('git commit -m "[T-1] docs\n\n- document Claude Code settings"'), False),
    ("co-authored trailer", bash('git commit -m "[T-1] add x\n\n- add x\n\nCo-Authored-By: A <a@b.c>"'), True),
    ("trailer via second -m", bash('git commit -m "[T-1] add x" -m "co-authored-by: A"'), True),
    ("-F with attribution text", bash("git commit -F msg.txt # Generated with [Claude Code]"), True),
    ("prose body", bash('git commit -m "[T-1] add x\n\nThis explains why."'), True),
    ("prose in single quotes", bash("git commit -m '[T-1] add x\n\nbecause reasons'"), True),
    ("heredoc with trailer", bash(HEREDOC_BAD), True),
    ("git -C good", bash('git -C /repo commit -m "[T-1] add x\n\n- add x"'), False),
    ("git -C prose", bash('git -C /repo commit -m "[T-1] add x\n\nprose"'), True),
]


def test_commit_message_guard():
    for name, stdin, expect_deny in CASES:
        out = run(stdin)
        if expect_deny:
            hso = json.loads(out)["hookSpecificOutput"]
            assert hso["hookEventName"] == "PreToolUse", name
            assert hso["permissionDecision"] == "deny", name
            assert "bullets only" in hso["permissionDecisionReason"], name
            assert "- migration 0031: a -> b" in hso["permissionDecisionReason"], name
        else:
            assert out == "", name
    # Codex may send the command as a list (argv)
    for argv, expect_deny in ((["git", "commit", "-m", "[T-1] add x\n\nprose"], True),
                              (["git", "commit", "-m", "[T-1] add x\n\n- add x"], False)):
        out = run(json.dumps({"tool_name": "Bash", "tool_input": {"command": argv}}))
        assert ("deny" in out) == expect_deny, argv
    # malformed stdin: silent, exit 0 (check=True asserts exit 0)
    for bad in ("", "not json", "[]", json.dumps({"tool_name": "Bash", "tool_input": "x"})):
        assert run(bad) == "", bad


if __name__ == "__main__":
    test_commit_message_guard()
    print("ok")

#!/usr/bin/env python3
"""Self-check for context-size-warn.py. Run: python3 test_context_size_warn.py"""
import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "context-size-warn.py")


def run(stdin: str, **env) -> str:
    return subprocess.run([sys.executable, HOOK], input=stdin, capture_output=True, text=True, check=True,
                          env={**os.environ, **env}).stdout


def entry(inp, cache_read=0, cache_create=0, model="claude-x", type_="assistant"):
    usage = {"input_tokens": inp, "cache_read_input_tokens": cache_read, "cache_creation_input_tokens": cache_create}
    return json.dumps({"type": type_, "message": {"model": model, "usage": usage}})


def transcript(*lines):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write("\n".join(lines) + "\n")
    f.close()
    return json.dumps({"transcript_path": f.name})


# below threshold: silent
assert run(transcript(entry(10, 100000, 5000))) == ""

# at/above threshold: JSON with the size (10 + 140000 + 20000 = 160010 -> 160k)
out = json.loads(run(transcript(entry(10, 140000, 20000))))["hookSpecificOutput"]
assert out["hookEventName"] == "UserPromptSubmit" and "~160k tokens" in out["additionalContext"]

# last assistant entry wins over an earlier larger one
assert run(transcript(entry(1, 200000), entry(1, 1000))) == ""
assert "~200k" in run(transcript(entry(1, 1000), entry(1, 200000)))

# synthetic model and non-assistant lines are skipped
assert "~200k" in run(transcript(entry(1, 200000), entry(1, 1000, model="<synthetic>"), entry(1, 1000, type_="user")))

# threshold override via env var
assert "~5k" in run(transcript(entry(5000)), CONTEXT_WARN_THRESHOLD="1000")

# missing keys count as 0
assert run(transcript(json.dumps({"type": "assistant", "message": {"model": "m", "usage": {}}}))) == ""

# big transcript: usage line older than the 2MB tail is found by the full-read fallback
pad = json.dumps({"type": "user", "message": {"content": "x" * 3_000_000}})
assert "~200k" in run(transcript(entry(1, 200000), pad))

# Codex rollout format: token_count event, null info skipped
def codex(total, info=True):
    payload = {"type": "token_count", "info": {"last_token_usage": {"total_tokens": total}} if info else None}
    return json.dumps({"timestamp": "t", "ordinal": 1, "type": "event_msg", "payload": payload})


assert run(transcript(codex(1000))) == ""
assert "~200k" in run(transcript(codex(1000), codex(200000), codex(0, info=False)))

# bad input: exit 0, no output (check=True asserts exit 0)
assert run(json.dumps({"transcript_path": "/nonexistent/x.jsonl"})) == ""
assert run(json.dumps({})) == ""
assert run("") == ""
assert run("not json") == ""
assert run(transcript("garbage", "{not json")) == ""
print("ok")

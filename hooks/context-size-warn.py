#!/usr/bin/env python3
"""UserPromptSubmit hook: warn the model when the context window is past the hand-over threshold."""
import json
import os
import sys

THRESHOLD = int(os.environ.get("CONTEXT_WARN_THRESHOLD", "150000"))
TAIL_BYTES = 2 * 1024 * 1024


def last_usage_size(lines):
    for line in reversed(lines):
        if b'"usage"' not in line and b'"token_count"' not in line:
            continue
        try:
            entry = json.loads(line)
            if entry.get("type") == "event_msg":  # Codex rollout record
                p = entry["payload"]
                if p.get("type") == "token_count" and p.get("info"):
                    # last_token_usage = the latest model call (≈ current context; drops after compaction); total_token_usage is cumulative. Checked in local Codex logs 2026-12-16, undocumented by OpenAI.
                    return p["info"]["last_token_usage"]["total_tokens"]
                continue
            msg = entry["message"]
            if entry.get("type") != "assistant" or msg.get("model") == "<synthetic>":
                continue
            u = msg["usage"]
            return sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def context_size(path):
    with open(path, "rb") as f:
        end = f.seek(0, os.SEEK_END)
        start = max(0, end - TAIL_BYTES)
        f.seek(start)
        lines = f.read().split(b"\n")
        if start:
            lines = lines[1:]  # first line is cut mid-way
        size = last_usage_size(lines)
        if size is None and start:
            f.seek(0)
            size = last_usage_size(f.read().split(b"\n"))
    return size


def main():
    try:
        size = context_size(json.load(sys.stdin)["transcript_path"])
        if size is None or size < THRESHOLD:
            return
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": (
                f"Context size: ~{size // 1000}k tokens (past the {THRESHOLD // 1000}k hand-over threshold). "
                "End this reply by offering to save the notes and give the hand-over (skill `session-handover`) "
                "so the user can /clear."),
        }}))
    except Exception:
        pass  # never block the prompt


main()

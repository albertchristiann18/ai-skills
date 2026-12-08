"""Codex SubagentStart/SubagentStop hook: keeps one marker file per running subagent for the statusline.

Never blocks or breaks Codex: exits 0 with no output on any error. Stores ids and model only, never message text.
"""

import json
import os
import sys
import time

MARKER_DIR = os.path.join(os.path.expanduser("~"), ".codex", "statusline-agents")


def main():
    data = json.load(sys.stdin)
    agent_id = data.get("agent_id")
    # agent_id becomes a file name, so reject anything that is not a plain string without separators
    if not isinstance(agent_id, str) or not agent_id or "/" in agent_id or "\\" in agent_id or agent_id.startswith("."):
        return
    path = os.path.join(MARKER_DIR, agent_id + ".json")
    if data.get("hook_event_name") == "SubagentStop":
        if os.path.exists(path):
            os.remove(path)
        return
    if data.get("hook_event_name") != "SubagentStart":
        return
    marker = {
        "agent_id": agent_id,
        "agent_type": data.get("agent_type"),
        "model": data.get("model"),
        "session_id": data.get("session_id"),
        "started_at": int(time.time() * 1000),
        # start payload's transcript_path is the child's rollout; its file name carries the child thread id
        "rollout_path": data.get("transcript_path"),
    }
    os.makedirs(MARKER_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(marker, f)
    os.replace(tmp, path)


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        pass
    sys.exit(0)

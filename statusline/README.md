# Status lines (Claude Code + Codex)

Both status lines are kept here, and the live paths are symlinks to these files.

| File | Live path (symlink) | Used by |
|---|---|---|
| `claude-statusline.sh` | `~/.claude/statusline.sh` | Claude Code `statusLine` command |
| `codex-statusline.py` | `~/.codex/statusline.py` | Codex custom status line (an MCP server) |

The subagent model in Claude Code's own agent list comes from a mod, `../mods/agent-row-model/`, not from the status line.

## Setup on a new machine

**Claude Code**
1. `ln -s ~/personal/ai-skills/statusline/claude-statusline.sh ~/.claude/statusline.sh`
2. In `~/.claude/settings.json`, set `"statusLine": { "type": "command", "command": "~/.claude/statusline.sh" }`.
3. Needs `jq`.
4. To load the agent-row mod in every session, add this to the `env` block of `~/.claude/settings.json`: `"CLAUDE_CODE_PLUGIN_DIRS": "~/personal/ai-skills/mods/agent-row-model"`. This needs Claude Code 2.1.326 or later.

**Codex** (tested on 0.173)
1. `ln -s ~/personal/ai-skills/statusline/codex-statusline.py ~/.codex/statusline.py`
2. `codex mcp add claude-style-statusline -- /opt/homebrew/bin/python3.14 -u ~/.codex/statusline.py`
   Use an absolute path to Python 3.8 or newer. A bare `python3` may be pyenv 3.7, which crashes on start, and then the provider never shows up.
3. In Codex, turn on **Custom status line** in `/experimental`, then restart Codex.
4. Open `/statusline`, choose **Choose a status line provider**, then pick **Claude-style statusline**. Don't type in the search box, because it only filters the checkbox items.
5. Self-test: `python3.14 -I ~/.codex/statusline.py --self-test`.
6. For real subagent state, add the `codex-subagent-hook.py` hook to `~/.codex/hooks.json` (needs `[features] hooks = true` in `~/.codex/config.toml`). Add one entry under `SubagentStart` and one under `SubagentStop`, with no matcher so every agent type is covered:
   `{ "hooks": [{ "type": "command", "command": "/opt/homebrew/bin/python3.14 ~/personal/ai-skills/statusline/codex-subagent-hook.py", "timeout": 5 }] }`
   Use the full absolute path if `~` is not expanded. Restart Codex afterwards.

## Known limits

- Codex 0.173 has no way to show more than one row (it has no `col` element and drops `\n`), so the footer is one line with `|` separators.
- Codex gives the script no subagent list. With the hook (setup step 6), the hook writes one marker file per running subagent to `~/.codex/statusline-agents/` and deletes it on stop. The script counts markers whose `session_id` is this thread and that are under 6 h old (`MARKER_MAX_AGE_S`, a cap for crashes that leave stale files). Markers hold only ids, type, model and start time, never message text. The script adds nickname, title and tokens from `~/.codex/state_5.sqlite` (read-only) when the agent id, or the thread id in the rollout file name, matches a `threads` row.
- Without the hook (no `statusline-agents/` folder), the script falls back to a guess: a child counts as "running" when its `thread_spawn_edges` row is `open` and its thread was updated in the last 30 s.
- Not checked against a live Codex: that `session_id` in the SubagentStart payload is the parent thread id. If it is not, no marker matches and the footer shows no subagents.
- A subagent killed without a SubagentStop event stays listed until the 6 h cap.
- Codex sends no git branch, so the script reads `.git/HEAD` in the session folder.

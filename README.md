# ai-skills

Personal Claude Code setup: model routing per kind of work.

| Work | Model | Where |
|---|---|---|
| Planning, docs, config | Opus 5.5 | main session |
| Exploration | Haiku | `agents/explorer.md` |
| Source-code changes | Sonnet 5.5 | `agents/implementer.md` |

- `rules/model-routing.md` — tells the main session when to delegate.
- `hooks/require-sonnet-for-code.sh` — PreToolUse hook; blocks source-code Edit/Write/NotebookEdit unless the acting model (main session or subagent) is Sonnet 5.5. Non-code files and the scratchpad pass.

## Install

```sh
REPO=~/personal/ai-skills
mkdir -p ~/.claude/agents ~/.claude/rules ~/.claude/hooks
ln -s $REPO/agents/explorer.md       ~/.claude/agents/explorer.md
ln -s $REPO/agents/implementer.md    ~/.claude/agents/implementer.md
ln -s $REPO/rules/model-routing.md   ~/.claude/rules/model-routing.md
ln -s $REPO/hooks/require-sonnet-for-code.sh ~/.claude/hooks/require-sonnet-for-code.sh
```

Then add to `~/.claude/settings.json` (merge into existing `hooks`):

```json
"hooks": {
  "PreToolUse": [
    {
      "matcher": "Edit|Write|NotebookEdit",
      "hooks": [
        { "type": "command", "command": "bash ~/.claude/hooks/require-sonnet-for-code.sh", "timeout": 10 }
      ]
    }
  ]
}
```

Needs `jq`. Restart Claude Code after installing.

## Known gaps

- Code written through shell commands (`sed -i`, heredocs) isn't seen by the hook; only the rule covers it.
- If a subagent's transcript can't be found, the hook allows the edit (fail-open).

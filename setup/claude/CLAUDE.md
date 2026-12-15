# Global preferences

Shared preferences (reporting, questions, commits, hand-over) live in `~/personal/ai-skills/rules/user-preferences.md`, auto-loaded via the `~/.claude/rules/` symlink. This file holds Claude-only details.

## Claude-only

- `~/.claude/hooks/commit-message-guard.py` enforces the commit-message rule.
- `context-size-warn.py` says when context passes ~150k; that triggers the `session-handover` skill.
- Hand-over "next command" uses `/clear` and `/<skill>` syntax.

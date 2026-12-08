# ai-skills

Personal Claude Code setup, shared by every repo on the laptop: model routing per kind of work,
shell/git guardrails, and the `/dev` workflow. `~/.claude/{agents,rules,hooks,skills}` hold
symlinks into this repo; other repos get nothing added.

| Work | Model | Where |
|---|---|---|
| Planning, docs, config | Opus 5.5 | main session |
| Exploration | Haiku | `agents/explorer.md` |
| Source-code changes | Sonnet 5.5 | `agents/implementer.md` |

**Rules** (`rules/`)
- `model-routing.md` — tells the main session when to delegate.
- `shell-and-git.md` — never `cd`; directory flags; which git commands auto-approve, prompt, or are denied.
- `code-reuse.md` — search for an existing helper before writing a new one.
- `context-files.md` — size budgets for `CLAUDE.md`, `SKILL.md`, rules, agents.

**Hooks** (`hooks/`)
- `require-sonnet-for-code.sh` — blocks source-code Edit/Write/NotebookEdit unless the acting model (main session or subagent) is Sonnet 5.5. Non-code files and the scratchpad pass.
- `git-read-autoapprove.py` — auto-approves Bash commands made only of read-only git + safe utils.
- `no-cd-guard.py` — denies a `cd` anywhere in a Bash command.

**Skills** (`skills/`)
- `dev` — `/dev <Feature>`: plan → spec → tickets → build → review, resuming from files. Design: `docs/dev-design.md`.
- `dev-tickets`, `dev-tdd`, `dev-review`, `dev-build` — the stages `/dev` calls.
- `note` — curated topic notes in the vault (by repo location); sole copy of the note rules. `/dev` records through it.
- `interface-design`, `shadcn` — UI work.

`/dev` also uses Matt Pocock's global skills (`wayfinder`, `to-spec`, `research`, `grilling`, `domain-modeling`): `npx skills add mattpocock/skills -g`.

## Install

```sh
REPO=~/personal/ai-skills
mkdir -p ~/.claude/agents ~/.claude/rules ~/.claude/hooks ~/.claude/skills ~/.local/bin ~/.config/ai-skills
ln -s "$REPO/scripts/resolve-information" ~/.local/bin/resolve-information
for f in explorer implementer; do ln -s $REPO/agents/$f.md ~/.claude/agents/$f.md; done
for f in model-routing shell-and-git code-reuse context-files knowledge-map; do ln -s $REPO/rules/$f.md ~/.claude/rules/$f.md; done
for f in require-sonnet-for-code.sh git-read-autoapprove.py no-cd-guard.py; do ln -s $REPO/hooks/$f ~/.claude/hooks/$f; done
for s in dev dev-tickets dev-tdd dev-review dev-build note interface-design shadcn; do ln -s $REPO/skills/$s ~/.claude/skills/$s; done
```

Create `~/.config/ai-skills/information-roots.json` locally with workspace roots mapped to existing information directories. Paths may be absolute or home-relative. Example:

```json
{
  "~/workspaces/group-a": "~/workspaces/group-a/information",
  "~/workspaces/group-b": "~/workspaces/group-b/information"
}
```

`~/.local/bin/resolve-information "<checkout-root>"` prints `<information>`. Plans live at `<information>/development_planning/<scope>/` and graphs at `<information>/graphify-out/<repo-name>/`. See `~/.claude/rules/knowledge-map.md` for scope naming.

Then add to `~/.claude/settings.json` (merge into existing `hooks` / `permissions`; substitute the resolved directory):

```json
"permissions": {
  "additionalDirectories": ["<information>"],
  "allow": ["Edit(<information>/**)", "Write(<information>/**)"],
  "ask":  ["Bash(git commit:*)", "Bash(git add:*)", "Bash(git push:*)"],
  "deny": ["Bash(cd:*)", "Bash(git reset --hard:*)", "Bash(git clean:*)", "Bash(git rebase:*)",
           "Bash(git branch -D:*)", "Bash(git rm:*)", "Bash(git filter-branch:*)"]
},
"hooks": {
  "PreToolUse": [
    {
      "matcher": "Edit|Write|NotebookEdit",
      "hooks": [
        { "type": "command", "command": "bash ~/.claude/hooks/require-sonnet-for-code.sh", "timeout": 10 }
      ]
    },
    {
      "matcher": "Bash",
      "hooks": [
        { "type": "command", "if": "Bash(git *)", "command": "python3 ~/.claude/hooks/git-read-autoapprove.py" },
        { "type": "command", "command": "python3 ~/.claude/hooks/no-cd-guard.py" }
      ]
    }
  ]
}
```

Optional: the ponytail plugin as the `implementer` persona — `/plugin install ponytail@ponytail`, then `"env": { "PONYTAIL_SUBAGENT_MATCHER": "^implementer$" }`.

Needs `jq` and `python3`. Restart Claude Code after installing.

## Known gaps

- Code written through shell commands (`sed -i`, heredocs) isn't seen by the Sonnet hook; only the rule covers it.
- If a subagent's transcript can't be found, the Sonnet hook allows the edit (fail-open).

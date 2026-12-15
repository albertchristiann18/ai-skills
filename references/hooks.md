# Hooks: Claude Code and Codex (official docs)

Checked 2026-12-15. Facts were read from the official pages through a summarizer, so the wording is close to the page, not verbatim. Re-check the URLs before changing a hook.

## Claude Code

Source: https://code.claude.com/docs/en/hooks
- Config: hooks live under `hooks` in settings: user `~/.claude/settings.json`, project `.claude/settings.json`, `.claude/settings.local.json`, managed policy, plugin `hooks/hooks.json`, skill/subagent frontmatter. Entries from all levels merge; they don't replace each other.
- Shape: `hooks` → event name → matcher groups `{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "...", "timeout": N}]}`.
- Events: SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse, PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch, Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop, StopFailure, Interrupt, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact, PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.
- Input (stdin JSON, all events): session_id, transcript_path, cwd, permission_mode, hook_event_name; also prompt_id, scratchpad_dir, effort, and agent_id/agent_type inside a subagent.
- Exit codes: 0 = success, JSON on stdout is applied; 2 = block (stderr becomes the reason) on events that can block; any other = non-blocking error.
- Can block with exit 2: PreToolUse, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, Stop, SubagentStop, TeammateIdle, TaskCreated, TaskCompleted, ConfigChange, PostToolBatch, PreCompact, PreModelSwitch, ElicitationResult, WorktreeCreate, WorktreeRemove.
- Cannot block: PostToolUse, PostToolUseFailure, Notification, SessionStart. PermissionRequest ignores exit 2; deny through its decision object.
- PreToolUse JSON: `hookSpecificOutput` with `hookEventName: "PreToolUse"` (required), `permissionDecision` allow|deny|ask|defer, `permissionDecisionReason`, `updatedInput`, `additionalContext`.
- When hooks disagree: deny > defer > ask > allow. Exit 2 = deny.
- Top-level `decision`/`reason` are deprecated for PreToolUse. Other top-level fields: `continue` (default true), `stopReason`, `systemMessage`.
- Timeouts: 600 s for command/http/mcp_tool hooks, 30 s for prompt hooks, 60 s for agent hooks. A timed-out PreToolUse command hook does not block (fails open).
- Hooks for one event run in parallel.
- Matcher: `*`, empty or missing = all; plain names or `a|b` lists match exactly; any other character makes it an unanchored JavaScript regex (e.g. `mcp__memory__.*`).
- Env vars: `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`.
- Subagents: hooks from settings, managed policy and plugins also run inside subagents.
- Security: use the permission system (allow/deny rules) for hard enforcement; hook `if` filters are best-effort. Admins can set `allowManagedHooksOnly`.

## Codex

Source: https://developers.openai.com/codex/hooks (redirects to https://learn.chatgpt.com/docs/hooks)
- Officially supported, on by default; turn off with `hooks = false` under `[features]` in config.toml. Non-managed hooks must be reviewed and trusted before they run.
- Files: `/etc/codex/hooks.json` (system), `$CODEX_HOME/hooks.json` i.e. `~/.codex/hooks.json` (user), `.codex/hooks.json` (trusted project), or inline `[hooks]` in config.toml. Using both hooks.json and inline `[hooks]` in one layer loads both and warns.
- Shape: same as Claude: `hooks` → event → matcher groups → `{"type": "command", "command": "..."}`.
- Events: PreToolUse, PermissionRequest, PostToolUse, PreCompact, PostCompact, UserPromptSubmit, SubagentStart, SubagentStop, Stop, PreModelRequest, PostModelRequest, Interrupt, SessionStart, SessionEnd (main thread only).
- Input (stdin JSON): session_id, transcript_path, cwd, hook_event_name, model; some events add permission_mode, turn_id, tool_name, tool_input.
- Exit codes: 0 = continue; 2 = block, reason on stderr. Other codes: not documented.
- PreToolUse: deny with `permissionDecision: "deny"` + `permissionDecisionReason` (legacy `decision: "block"` + `reason` also accepted); can also rewrite the input.
- PermissionRequest: allow or deny. UserPromptSubmit: can block. PreCompact: `continue: false` stops compaction.
- Stop/SubagentStop: `decision: "block"` means "keep going", not reject. PostToolUse `decision: "block"` does not undo the command.
- PreModelRequest/PostModelRequest: diagnostic only. Interrupt cannot be prevented.
- Matchers apply to tool_name: shell commands match as `Bash`; file edits are `apply_patch` (also matchable as `Edit` or `Write`); MCP tools `mcp__server__tool`. Hosted tools (e.g. web search) are not covered. UserPromptSubmit, Stop and Interrupt ignore the matcher.
- Timeouts: 600 s default; SessionEnd and Interrupt default 1 s, max 3 s. Commands run in the session cwd.
- Env vars: only plugin hooks get PLUGIN_ROOT/PLUGIN_DATA (and CLAUDE_PLUGIN_* for compatibility); no `CLAUDE_PROJECT_DIR`, so use `cwd` from stdin.
- The docs call hooks "a useful guardrail, not a complete enforcement boundary".

Source: https://learn.chatgpt.com/docs/config-file/config-advanced
- `notify` is separate: `notify = [...]` in ~/.codex/config.toml runs a program on `agent-turn-complete` only; it can't inspect or block anything.

## Docs check 2026-12-16 (quoted from the pages)

Codex:
- https://learn.chatgpt.com/docs/hooks — PreToolUse "allow" only with an input rewrite: "Return `updatedInput` only with `permissionDecision: "allow"`; other `updatedInput` shapes are reported as errors." `permissionDecision: "ask"` is "parsed but not supported yet."
- Same page — PermissionRequest can approve: "`hookSpecificOutput.decision.behavior` set to `"allow"` or `"deny"`"; "any `deny` wins."
- Same page — UserPromptSubmit adds context: "Plain text on `stdout` is added as extra developer context." and "`hookSpecificOutput.additionalContext` is added as extra developer context."
- Same page — `transcript_path`: "Path to the session transcript file, if any." Its format "isn't a stable interface for hooks and may change over time." No documented context-size record; `PostModelRequest` includes `token_usage`.
- https://learn.chatgpt.com/docs/agent-approvals-security — under `on-request`, "commands allowed by the sandbox can run without approval." Whether `git status` runs unprompted in the `read-only` sandbox: not documented.
- https://learn.chatgpt.com/docs/agent-configuration/rules — `.rules` "`allow`: Run the command outside the sandbox without prompting."; "Codex applies the most restrictive decision when more than one rule matches."

Claude Code:
- https://code.claude.com/docs/en/memory — "Rules without `paths` frontmatter are loaded at launch with the same priority as `.claude/CLAUDE.md`." "Personal rules in `~/.claude/rules/` apply to every project on your machine." With `paths`: "These conditional rules only apply when Claude is working with files matching the specified patterns."
- https://code.claude.com/docs/en/permissions — "PreToolUse hook decisions don't bypass permission rules. Claude Code evaluates deny and ask rules regardless of what a PreToolUse hook returns: a matching deny rule blocks the call." Order: "deny, then ask, then allow."
- Same page — compound commands: "Deny and ask rules apply when any subcommand matches them." So `Bash(cd:*)` also catches `foo && cd x`.
- Same page — "A Bash rule matches the command text Claude writes ... It doesn't match the same program invoked in a different form." Example: `Bash(git push *)` does not stop `git -C . push origin main`. So `Bash(git clean:*)` misses `git -C <path> clean` (inference from the example), which is why Claude also runs `no-destructive-git-guard.py`.

## Porting a Claude PreToolUse guard to Codex

- Keep `Bash` as the matcher; exit 2 + stderr reason works in both.
- If the script prints JSON, Codex reads `permissionDecision`/`permissionDecisionReason`; Claude also needs `hookEventName` in `hookSpecificOutput`.
- Claude's `ask` and `defer` have no documented Codex equivalent (not checked).
- Don't rely on `CLAUDE_PROJECT_DIR`; read `cwd` from stdin.
- Codex runs shell through `exec_command`; a later `write_stdin` poll can deliver the original command's PostToolUse. Test guards against that path.
- Not covered in Codex: hosted tools such as web search.

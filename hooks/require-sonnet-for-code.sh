#!/usr/bin/env bash
# PreToolUse (Edit|Write|NotebookEdit): block code edits unless the active model is Sonnet 5.5.
# Hook input has no model field, so the model comes from the latest assistant entry in the transcript.

REQUIRED="claude-sonnet-5-5"

input=$(cat)
file=$(jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' <<<"$input")
transcript=$(jq -r '.transcript_path // empty' <<<"$input")
# Subagent call: transcript_path is the main session's; use the subagent's own transcript
agent_id=$(jq -r '.agent_id // empty' <<<"$input")
[ -n "$agent_id" ] && transcript="${transcript%.jsonl}/subagents/agent-$agent_id.jsonl"

# Scratchpad is exempt
case "$file" in
  /private/tmp/claude-*|/tmp/claude-*) exit 0 ;;
esac

# Only source code is gated; docs (.md, .txt, ...) and config pass on any model
case "${file##*.}" in
  py|go|js|jsx|ts|tsx|mjs|cjs|java|kt|rb|rs|php|c|h|cc|cpp|hpp|cs|swift|scala|sql|sh|bash|zsh|ipynb) ;;
  *) exit 0 ;;
esac

[ -f "$transcript" ] || exit 0

model=$(tail -n 2000 "$transcript" \
  | grep '"type":"assistant"' \
  | jq -r '.message.model // empty' 2>/dev/null \
  | grep -v '^<synthetic>$' \
  | tail -n 1)

# Unknown model: don't block
[ -n "$model" ] || exit 0

case "$model" in
  "$REQUIRED"*) exit 0 ;;
esac

echo "Code change blocked: active model is $model. Run \`/model $REQUIRED\`, then retry. (Just switched? Retry once — the transcript records the new model after this response.)" >&2
exit 2

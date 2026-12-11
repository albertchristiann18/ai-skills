---
name: token-efficient-work
description: Reduce token use in Claude Code or Codex when repository exploration, tool output, or conversation context grows.
---

Use the session's existing model routing. Batch related file searches, reads, tracing, and verification into one brief per coherent task for the configured `explorer`. Ask for conclusions, `path:line` references, and the smallest excerpt needed to verify them. Ask that explorer for missing evidence before repeating its reads. Keep direct reads within the active routing rules.

For shell output, start with filenames, counts, summaries, or selected lines. Preserve the command's exit status and keep the relevant failure details. Inspect the exact diff or diagnostic when deciding correctness, security, or whether a check passed.

If shell output still dominates and the user requests an RTK trial, review the [current release](https://github.com/rtk-ai/rtk/releases/latest) and [security advisories](https://github.com/rtk-ai/rtk/security/advisories). Use the official `rtk-oss` edition for local filtering. Try a supported read-only command explicitly, such as `rtk git status` in a test repo. Use ordinary tools if RTK is absent. Keep telemetry and raw-output recall disabled for the trial. Leave global hooks, project filters, pipelines, and the API proxy out of the local trial.

Compare like-for-like tasks with the session's usage report when available. Treat `rtk gain` as an estimate of shell-output savings. If accumulated context dominates, follow the existing handoff procedure and save findings before starting a fresh session.

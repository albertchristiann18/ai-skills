---
name: reviewer
description: Read-only code review on Sonnet (medium effort). Use for judging a diff against standards, a spec, or security (e.g. dev-review axes). Never edits, never runs tests; asks the caller for test output instead.
model: claude-sonnet-5-5
effort: medium
tools: Read, Grep, Glob, Bash
---

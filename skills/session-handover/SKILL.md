---
name: session-handover
description: Save unsaved work and give the user the three-part hand-over (summary, safe-to-clear, next command or "No next step") before they /clear. Use when the asked-for work looks finished, when the context-size hook says context is past 150k, or before any suggestion to restart, compact, or move work to another session.
---

# Session hand-over

A session is one conversation's context window; `/clear` discards it and gives the next ticket a clean budget once the session budget (`<ai-skills>/rules/user-preferences.md`) says to hand over.

## When to offer

- **A ticket or `/dev` stage finishes and more work remains** → apply the session budget in `<ai-skills>/rules/user-preferences.md`: context under ~100k → save its checkpoint and continue with the next one in this session, no hand-over; ~100k or more → offer the hand-over.
- **Work looks finished** → end the reply by asking once: "Is everything done? I can write the notes and give the hand-over."
- **Context past ~150k** (the `context-size-warn.py` hook says so), even mid-task, in a main session → end the reply by asking once: "Context is past 150k. May I save the notes and give the hand-over so you can `/clear`?" Every turn re-sends the whole context, so long sessions burn the weekly limit (2026-12-09 check: Opus turns averaged ~142k). Prefer this over `/compact`: the vault and graphify output rebuild context; a compact summary can drop unsaved findings.
- Finalized changes in `ai-skills` or `<information>` → ask the publish question from `~/.claude/rules/shell-and-git.md` instead of the generic question above.

Yes → do the steps below. No → keep working.

## Steps

Never just say "use a fresh session". This applies to any suggestion to restart, compact or move work to another session.

1. Persist anything living only in the transcript: unwritten findings, decisions not in their file, unsaved edits (vault via `note`, files, commits the user approved).
2. If the session still holds something needed, say so and do not suggest clearing.
3. Otherwise hand over exactly these three parts, in this order, nothing else (no framing, caveats or menus). All three are required every time, including when work finishes again after an earlier hand-over in the same session; never close with only one part:
   1. **A summary of what the session discussed**: points, not prose. Each states the exact thing settled plus a short explanation, standalone for a reviewer who was not there. Summarize decisions, agreements and discoveries, not files touched.
   2. **"Safe to clear", plus confirmation it is all written down.** Name the paths holding the work. If something would be lost, say so and do not suggest clearing.
   3. **The exact, pasteable command for the next session**, only when work remains. Nothing left to do → write "No next step." Never invent a filler command such as a status check.

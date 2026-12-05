# Mistake History

Historical incident records, searched only when relevant.
Active prevention rules live in ~/.claude/rules/mistakes.md.

Paths in incident entries are relative to the ai-skills repository
unless an absolute path is given.

## Log
- 2026-12-05 [codex] Read several configuration and workflow files in the main session instead of delegating discovery to Explorer, then delayed recording the repeat until the user raised it → **Do instead:** delegate multi-file discovery and record recognized repeats in the same turn. Fix: rules/model-routing.md and rules/mistakes.md.
- 2026-12-05 [codex] Saved finalized knowledge-base and skill changes locally without asking for scoped commit and push approval or surfacing that publication was pending; the user had to ask why the changes were not pushed → **Do instead:** at completion, name the repository and exact batch, ask whether the work is done and may be committed and pushed, and report the local or published state. Fix: `rules/shell-and-git.md` (Finalized changes to skills and information) and `skills/note/SKILL.md`. (repeat 2026-12-05: when discussing pending information-vault publication, omitted the unstaged Graphify outputs and relocated planning files until the user pointed them out. Check Git status for the complete finalized vault batch, including graphify-out/, development_planning/, and retired plan paths.)
- 2026-12-05 [codex] Exported a Graphify Canvas and more than 5,700 generated code notes into the Obsidian planning vault before clarifying what the user wanted to browse; the user later reported slower opening → **Do instead:** use linked Obsidian notes for idea navigation and the Graphify graph for code lookup. Establish a need for an Obsidian code export before adding it to the planning vault. Fix: archived the generated export outside the vault and kept Graphify refresh on demand. See `<information>/Obsidian Planning and Graphify.md`.

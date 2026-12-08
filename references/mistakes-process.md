# Recording a mistake

Loaded on demand from `rules/mistakes.md`. Not auto-loaded.

## Models

- Opus main session determines whether a mistake occurred and decides
  any new lesson or change to policy.
- Haiku explorer searches detailed history for relevant incidents and
  duplicates. Do not launch it merely to reread the already-loaded rules file.
- A `writer` agent (Sonnet) records established lessons and updates
  existing incident metadata. It may read its known target files to edit
  them safely.

Give workers only the incident, established lesson, relevant paths and
safe evidence. Do not pass the whole transcript. Unresolved judgment
returns to the main session.

Hook/source-code fixes still use implementer and the normal repo gates.

## Locations

Resolve `<information>` for the affected checkout using the shared knowledge map.

- Generic and personal-repo prevention rules: `rules/mistakes.md`.
- Generic incident history:
  ~/personal/ai-skills/references/mistakes-history.md
- Company-specific prevention rules:
  <information>/Mistakes.md
- Company-specific incident history:
  <information>/Mistakes History.md

ai-skills is public. Do not put company internals, hosts, services,
repositories, tables, tickets, people, secrets or PII there. Local vault
folder paths are allowed. If the correct destination is unclear, ask.

Keep history outside automatically loaded rules directories. Do not
automatically import it from CLAUDE.md or another rule.

Private vault changes use /note maintenance with exact paths and
established changes. Preserve the special files' formats; do not create
an extra topic note merely because a mistake was logged.

## Recording

1. Record an actual mistake in the same turn it is recognised: a
   correction, retracted claim, command failure caused by a wrong
   assumption, broken rule or verified setup/process error.

2. Check the active rules first. If the matching history entry is not
   known, use one bounded Haiku search before adding anything.

3. For a new lesson, Opus establishes the correction. Sonnet records a
   concise history entry and updates the canonical rule only when needed.
   Reference that rule instead of copying the incident into several files.

4. For a known repeat, update the existing entry's occurrence count and
   last-seen date once per distinct incident. Add narrative only for new
   evidence, consequences or a changed remedy. Use `unknown` for an
   uncounted historical total; never invent a count.

5. Batch related updates. Do not spawn a writer for each sentence.
   Unchanged information is a no-op.

6. Report one line after a successful update:
   `logged mistake: <title>`
   or
   `updated mistake: <title>`

History entries contain a title, actor, dates, concise incident, corrective
rule/reference, safe evidence, occurrence count and current status.
Do not mark a repair verified without verification.

Keep `rules/mistakes.md` under roughly 500 words. Move incident detail to
history, not into another automatically loaded rule.

Commit generic updates with the related ai-skills work. Push only when
the user has authorized those changes; approval for a different earlier
change is insufficient. Private vault backup follows /note's existing
authorization.

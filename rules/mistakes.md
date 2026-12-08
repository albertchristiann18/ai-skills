# Mistakes

Keep actionable prevention rules here. This file loads every session, so
every active model reads it. Detailed incident history is loaded only when
needed.

## Models

- Opus main session determines whether a mistake occurred and decides
  any new lesson or change to policy.
- Haiku explorer searches detailed history for relevant incidents and
  duplicates. Do not launch it merely to reread this already-loaded file.
- A general-purpose Sonnet agent records established lessons and updates
  existing incident metadata. It may read its known target files to edit
  them safely.

Give workers only the incident, established lesson, relevant paths and
safe evidence. Do not pass the whole transcript. Unresolved judgment
returns to the main session.

Hook/source-code fixes still use implementer and the normal repo gates.

## Locations

Resolve `<information>` for the affected checkout using the shared knowledge map.

- Generic and personal-repo prevention rules: this file.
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

Keep this file under roughly 800 words. Move incident detail to history,
not into another automatically loaded rule.

Commit generic updates with the related ai-skills work. Push only when
the user has authorized those changes; approval for a different earlier
change is insufficient. Private vault backup follows /note's existing
authorization.

## Current prevention rules

- **Model routing:** exploration across files uses Haiku explorer. Source
  changes and writing tests use Sonnet implementer, subject to the
  main-Sonnet exception in rules/model-routing.md. Running tests and
  build verification use Haiku explorer. Ask the assigned agent
  for missing evidence instead of repeating its work. Review sub-agents
  (e.g. dev-review axes) run as explorer; never spawn general-purpose
  without an explicit model. No `[model]` tag in Agent descriptions
  (`rules/model-routing.md` step 6). Every explorer brief for code names
  the repo's graph directory and asks for graph-first lookup
  (`rules/knowledge-map.md` step 5).

- **Credentials:** never print credential files or broadly read ~/.ssh
  contents. Retrieve only the needed non-secret field or metadata.

- **Permission diagnosis:** verify the relevant permission before blaming
  IAM. Distinguish OS Login permissions from metadata-key checks in SSH
  troubleshooting.

- **Shell discipline:** use literal paths, the intended working directory,
  uv run for Python, and the designated scratchpad for temporary files.
  Respect the shell guard. Do not send throwaway assignments, no-op probes
  or bypass-shaped commands.

- **Scoped commits:** stage and commit only intended paths. Do not combine
  commit -a with a pathspec or include unrelated staged changes. For staged
  removals (`git rm --cached`), commit the index with no pathspec (`--only`
  recommits file content); check `git show --stat` shows deletions before push. Run `git log @{u}..HEAD` as its own command and
  review it; push in a separate command, never chained.

- **Git authentication:** check URL rewrites and the active authorized
  account before diagnosing fetch/push failures. Keep detailed workarounds
  in history. Do not change global Git configuration casually.

- **Runtime consistency:** test a registered script using the exact
  interpreter its registration will run. Register an absolute interpreter
  path when required.

- **Go installation:** install a local command from its module:
  `go -C <repo> install ./cmd/<name>`.

- **Rule changes:** review touched files against the new rule itself,
  including the public-repo privacy constraint.

- **Replies:** default to about four short sentences when that is enough.
  Explicit requests for full content take precedence. Keep substantive
  decisions visible; do not silently omit them.

## Open repair

The no-shell-var-guard.py redirect bypass was last observed on 2026-12-02.
Its repair is unverified. Keep the guard enabled and respect its intent.
Repair it through the normal implementation and verification workflow;
do not probe the live guard with throwaway or bypass-shaped commands.

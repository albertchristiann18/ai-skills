# Mistakes

Actionable prevention rules; this file loads every session.

When a mistake is recognised (a correction, retracted claim, failure from a wrong assumption, broken rule or verified process error), record it in the same turn: follow `~/personal/ai-skills/references/mistakes-process.md` (who records it, where, entry format). Company-specific mistakes go to `<information>/Mistakes.md`, never into ai-skills (public repo).

## Current prevention rules

- **Model routing:** cross-file exploration → Haiku `explorer`. Source changes and tests → Sonnet `implementer` (main-Sonnet exception in `rules/model-routing.md`). Test runs and build verification → `explorer`. Ask the assigned agent for missing evidence instead of repeating its work. Review sub-agents (e.g. dev-review axes) → `reviewer` (Sonnet, medium effort), their test runs → `explorer`. Doc and note writes → `writer` (Sonnet). Never spawn general-purpose. No `[model]` tag in Agent descriptions (`rules/model-routing.md` step 6). Every explorer brief for code names the repo's graph directory and asks for graph-first lookup (`rules/knowledge-map.md` step 5).
- **Credentials:** never print credential files or broadly read ~/.ssh contents; retrieve only the needed non-secret field or metadata.
- **Permission diagnosis:** verify the relevant permission before blaming IAM. In SSH troubleshooting, distinguish OS Login permissions from metadata-key checks.
- **Shell discipline:** literal paths, the intended working directory, uv run for Python, the designated scratchpad for temporary files. Respect the shell guard; no throwaway assignments, no-op probes or bypass-shaped commands.
- **Scoped commits:** stage and commit only intended paths; never combine commit -a with a pathspec or include unrelated staged changes. For staged removals (`git rm --cached`), commit the index with no pathspec (`--only` recommits file content) and check `git show --stat` shows deletions before push. Run `git log @{u}..HEAD` as its own command and review it; push in a separate command, never chained. Before claiming what a push sends, check `git merge-base --is-ancestor <remote-head> HEAD`; an `A..HEAD` range does not prove A is an ancestor.
- **Git authentication:** check URL rewrites and the active authorized account before diagnosing fetch/push failures. Keep detailed workarounds in history. Don't change global Git configuration casually.
- **Runtime consistency:** test a registered script with the exact interpreter its registration will run; register an absolute interpreter path when required.
- **Go installation:** install a local command from its module: `go -C <repo> install ./cmd/<name>`.
- **Rule changes:** review touched files against the new rule itself, including the public-repo privacy constraint.
- **Replies:** default to about four short sentences when enough. Explicit requests for full content take precedence. Keep substantive decisions visible; never silently omit them.

## Open repair

The no-shell-var-guard.py redirect bypass was last observed on 2026-12-02. Its repair is unverified. Keep the guard enabled and respect its intent. Repair it through the normal implementation and verification workflow; do not probe the live guard with throwaway or bypass-shaped commands.

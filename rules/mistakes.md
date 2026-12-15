# Mistakes

Actionable prevention rules; this file loads every session.

When a mistake is recognised (a correction, retracted claim, failure from a wrong assumption, broken rule or verified process error), record it in the same turn: follow `~/personal/ai-skills/references/mistakes-process.md` (who records it, where, entry format). Company-specific mistakes go to `<information>/Mistakes.md`, never into ai-skills (public repo).

## Current prevention rules

- **Credentials:** never print credential files, env vars or `.env` contents, or broadly read `~/.ssh`; check a file's type (`head -1`, `grep -c PrivateKey`) before printing it; retrieve only the needed non-secret field.
- **Permission diagnosis:** verify the relevant permission before blaming IAM; in SSH, tell OS Login permissions from metadata-key checks.
- **Shell discipline:** `uv run` for Python, scratchpad for temp files; no no-op probes or bypass-shaped commands. The no-shell-var-guard redirect bypass (last seen 2026-12-02) is unrepaired; fix it only via the normal implementation workflow.
- **Scoped commits:** stage only intended paths; never `commit -a` with a pathspec. For `git rm --cached`, commit the index with no pathspec and check `git show --stat`.
- **Git authentication:** check URL rewrites and the active account before diagnosing fetch/push failures; don't change global Git config casually.
- **Runtime consistency:** test a registered script with the exact interpreter its registration runs.
- **Go installation:** `go -C <repo> install ./cmd/<name>`.
- **Complete surveys:** never `head`-cap a listing that drives a decision or a count; count first and say when output was truncated.
- **Rule changes:** review touched files against the new rule, incl. the public-repo privacy constraint.

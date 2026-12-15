---
name: dev-review
description: Review the changes since a fixed point (commit, branch, tag, or merge-base) along three axes — Standards (does the code follow this repo's documented coding standards?), Spec (does the code match the ticket/spec?) and Security (does it open a real trust-boundary hole?). Runs the three reviews in parallel sub-agents and reports them side by side. Invoked by dev-build as its mandatory review gate; also when the user asks to review a branch, a PR, or work since X.
---

Three-axis review of the diff between `HEAD` and a fixed point:

- **Standards** — does the code conform to this repo's documented coding standards?
- **Spec** — does the code faithfully implement the ticket / spec?
- **Security** — does the change let an actor cross a trust boundary it shouldn't, or break the fixed **security baseline** (`references/security-baseline.md`)? Uses the Cloudflare `security-audit` skill (`~/.claude/skills/security-audit/`) in guidance mode plus the baseline.

All three axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings.

## Process

Resolve `<information>` and the planning scope using `~/.claude/rules/knowledge-map.md` before discovering or writing planning files.

### 1. Pin the fixed point

Use the fixed point the caller passed — a commit SHA, branch name, tag, `main`, `HEAD~5`, etc. If none was passed, ask for it.

Capture the diff command once: `git -C <repo> diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base). Also note the list of commits via `git -C <repo> log <fixed-point>..HEAD --oneline`. When reviewing uncommitted work (as `dev-build` does before committing), use `git -C <repo> diff <fixed-point>` plus untracked files from `git -C <repo> status --short`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here — not inside three parallel sub-agents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. What the caller passed — `dev-build` passes the ticket text and `<information>/development_planning/<slug>/spec.md`.
2. A path the user passed as an argument.
3. A spec under `<information>/development_planning/<scope>/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources

Anything in the repo that documents how code should be written: the repo's `CLAUDE.md`, its `.claude/rules/*.md` that apply to the diff's paths (respect `paths:` frontmatter), `CODING_STANDARDS.md`, `CONTRIBUTING.md`, plus the global `~/.claude/rules/code-reuse.md`.

On top of whatever the repo documents, the Standards axis always carries the **smell baseline** below — a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Judgement call, except Speculative Generality.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation — except **Speculative Generality**, which is hard. Like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name** — a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code** — the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy** — a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps** — the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession** — a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches** — the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery** — one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change** — one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality** — abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains** — long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man** — a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest** — a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.

### 4. Spawn the three sub-agents in parallel

Send a single message with three `Agent` tool calls. Use the `reviewer` subagent (Sonnet, medium effort, read-only) for all three. First send one `explorer` (Haiku) call to gather the context bundle the axes need: callers and definitions of changed symbols, related tests, and the spec text. Paste the bundle into each prompt. Reviewers don't search. If a reviewer returns a `Needs context` list or needs a test or build run, send it to `explorer` and re-run only that axis with the result. Never spawn `general-purpose`. In Codex, per its instructions, one reviewer covers all three axes for a small or medium diff.

**Standards sub-agent prompt** — include:

- The full diff command and commit list.
- The list of standards-source files you found in step 3, **plus the smell baseline from step 3** pasted in full — the sub-agent has no other access to it.
- The brief: "Report — per file/hunk where relevant — (a) every place the diff violates a documented standard: cite the standard (file + the rule); (b) any baseline smell you spot: name it and quote the hunk; and (c) overcomplication — code a senior engineer would call overcomplicated, or far longer than it needs to be — and imports, variables or functions the diff itself left unused: quote the hunk. Distinguish hard violations from judgement calls — documented-standard breaches can be hard; baseline smells are judgement calls except Speculative Generality, which is hard; a documented repo standard overrides the baseline. Skip anything tooling enforces. Under 400 words."

**Spec sub-agent prompt** — include:

- The diff command and commit list.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour or edits in the diff that weren't asked for (scope creep — incl. drive-by refactors, renames, comment edits or reformatting of untouched code); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words."

**Security sub-agent prompt** — include:

- The diff command and commit list.
- The absolute paths of `references/security-baseline.md` (this skill's folder) and `<ai-skills>/references/review-redaction.md`.
- The brief: "Two passes. **(1) Baseline:** read `security-baseline.md` and check the diff against every row. A **Block** row the diff adds or touches is a hard finding on its own — it does not need the principal/outcome proof below. Report it as `[baseline <id>] file:line — what — smallest fix`. If the diff touches dependency manifests, also run the repo-sweep commands the repo supports. **(2) Trust boundary:** read `~/.claude/skills/security-audit/SKILL.md` and use it in **guidance mode** only — a focused review of this diff, not the full audit: no output directory, no audit artifacts. Open only the reference files (`WEB-PROTOCOL-AND-AUTH.md`, `DATA-ISOLATION-AND-LIFECYCLE.md`, …) that match what the diff touches. Read the code the diff calls and is called by, not just the hunks. Report only findings with a concrete affected principal, resource and security outcome, backed by source evidence (file:line). For each: severity (critical/high/medium/low/informational), the boundary crossed, the evidence, the smallest fix. Label anything without that evidence as an unconfirmed lead, not a finding. **Both passes:** follow `review-redaction.md` — never write a secret or PII value; cite file:line, kind and `****last4`. A leaked secret → tell the user to revoke/rotate it at the provider first. Nothing found → say so. Under 500 words."

If the spec is missing, skip the Spec sub-agent and note this in the final report. The Security axis always runs.

### 5. Aggregate

Present the three reports under `## Standards`, `## Spec` and `## Security` headings, verbatim or lightly cleaned. Do **not** merge or rerank findings — the axes are deliberately separate (see _Why separate axes_).

**Hard** findings, for callers that gate on them: a documented-standard breach or Speculative Generality (Standards); a missing or incorrect requirement, or scope creep (Spec); a confirmed critical, high or medium finding, or any **Block** row of the security baseline (Security). Everything else — other baseline smells, security-baseline **Flag** rows, low/informational security findings, unconfirmed leads — is a judgement call.

The aggregated report follows `<ai-skills>/references/review-redaction.md` too: re-check sub-agent output for secret or PII values before presenting it.

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes — that's the reranking the separation exists to prevent.

## Why separate axes

A change can pass one axis and fail another:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the issue asked but breaks the project's conventions → **Spec pass, Standards fail.**
- Clean, on-spec code that trusts a caller-supplied tenant id → **Standards and Spec pass, Security fail.**

Reporting them separately stops one axis from masking the other.

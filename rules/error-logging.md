---
paths:
  - "**/*.go"
  - "**/*.py"
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
  - "**/*.sql"
  - "**/*.sh"
---

# Error logging: one log line, full call chain

Applies to every code change in every repo. One log line tells where an error started and which calls it went through (a → b → c, failing in c).

- **Wrap at every layer.** A function that gets an error back adds what it was doing and the key IDs, then returns it. Use the repo's own wrapper (e.g. a Go repo's `pkg/errors` `Wrap` + breadcrumbs, Python `raise … from err`). Keep the stack trace from where the error started.
- **Log once, at the top.** Only the entry point (HTTP controller, queue consumer, scheduled job) logs it and reports it to the error tracker, with the whole chain and stack.
- **Lower layers never log an error they return.** They log only an error they swallow on purpose (best-effort work), with the same IDs.
- **Context = IDs only**: record IDs, types, hosts and counts. Never customer lists, PII, secrets, tokens or payload bodies (`references/review-redaction.md`).
- A repo whose `CLAUDE.md` sets a different logging rule wins for that repo.

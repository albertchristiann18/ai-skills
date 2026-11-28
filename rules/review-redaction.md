# Redact secrets and PII in review output

Applies to every review, audit, scan or security sweep — and any sub-agent running one.

- Never reproduce a secret value (API key, token, password, private key, connection string with creds, cookie/session value) in output: report, PR/Jira comment, note, commit message, chat.
- Cite instead: `file:line`, the kind (`AWS access key`, `DB password`), and at most the last 4 chars as `****abcd`.
- Same for customer PII (NIK, phone, email, name, account/loan numbers): cite location and kind only.
- Quoting a hunk that contains a secret → replace the value with `<REDACTED>` before quoting.
- Scanner output (gitleaks, trufflehog, audit tools) → summarize; never paste raw matches.
- Don't print env vars, `.env` contents, or credential files to find out what they hold.

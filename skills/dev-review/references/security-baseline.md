# Security baseline

Fixed checklist the Security axis runs on every diff, on top of the `security-audit` trust-boundary read. It applies even when the repo documents nothing.

Rules:

- **Block** items are **hard** findings when the diff adds or touches the pattern. No principal/outcome proof needed — the pattern itself is the finding.
- **Flag** items are judgement calls.
- Check only what the diff adds or touches, plus code it calls or is called by. Skip anything tooling in the repo already enforces (a linter rule, CI scanner).
- Placeholders (`changeme`, `xxx`, `<your-key>`, test fixtures clearly fake) are not secrets.
- **Never echo a secret or PII value in the report** — see `~/personal/ai-skills/references/review-redaction.md`.

## Secrets and config

| # | Check | Look for | Level |
|---|---|---|---|
| S1 | Hide API keys: no hardcoded secret, key, token, password, private key in code, config, tests, fixtures, docs | `password=`, `secret`, `api_key`, `token`, `Bearer `, `-----BEGIN`, `AKIA`, `sk-`, `ghp_`, `xox`, long base64/hex literals | Block |
| S2 | Env variables: secrets read from env / secret manager, not literals; `.env.example` holds names only | literal fallback `os.getenv("X", "<real value>")`, `process.env.X \|\| "<value>"` | Block |
| S3 | No credential file committed; `.gitignore` covers them | `.env`, `.env.*` (not `.example`), `*.pem`, `*.key`, `*.p12`, `credentials.json`, service-account JSON, `id_rsa` | Block |
| S4 | No secret reaches the client | secret in frontend code or `NEXT_PUBLIC_*` / `VITE_*` / `REACT_APP_*` var, mobile bundle, HTML | Block |
| S5 | No secret or PII in logs, errors, responses, URLs | logging request bodies/headers/tokens/passwords; token in query string; exception text returned to client | Block |
| S6 | Debug mode off in prod config | `DEBUG=True`, `app.debug`, `FLASK_DEBUG`, `gin.DebugMode`, stack traces in responses, GraphQL playground/introspection, unauthenticated Swagger in prod | Block |
| S7 | Exposed files: nothing sensitive served publicly | static root = repo root, `.git/`, `.env`, backups (`*.bak`, `*.sql`), prod source maps, directory listing | Block |

## Transport

| # | Check | Look for | Level |
|---|---|---|---|
| T1 | Enforce HTTPS: outbound calls and configured URLs use `https://` | `http://` to non-localhost hosts in code/config | Block |
| T2 | TLS verification never disabled | `verify=False`, `InsecureSkipVerify: true`, `rejectUnauthorized: false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `CURLOPT_SSL_VERIFYPEER` 0, trust-all `TrustManager` | Block |
| T3 | New public server redirects HTTP→HTTPS and sets HSTS (or the LB/proxy does) | listener on plain HTTP with no redirect | Flag |

## Auth and access

| # | Check | Look for | Level |
|---|---|---|---|
| A1 | Authentication on every new endpoint/handler/job trigger | route with no auth middleware/decorator; `AllowAny`, `@csrf_exempt` + no auth, `permitAll` | Block |
| A2 | Lock admin routes: role/permission check server-side | `/admin`, `/internal`, ops/backoffice routes checked only in UI | Block |
| A3 | Object ownership (IDOR): resource fetched by id is checked against caller | `get(id=request.id)` with no user/tenant filter | Block |
| A4 | Hash passwords with bcrypt / argon2 / scrypt / PBKDF2 (high iterations); constant-time compare | plaintext, `md5`, `sha1`, unsalted `sha256`, `==` on hashes/tokens | Block |
| A5 | Expiring reset links: reset/verify/magic/OTP tokens are CSPRNG, single-use, short-lived (reset ≤ 1h), invalidated on use and on password change | no expiry field, reusable token, `Math.random`/`random.random` | Block |
| A6 | Rate limiting on login, signup, OTP, password reset, and expensive public endpoints | new such endpoint with no limiter (app, gateway or LB) | Block |
| A7 | Rate limiting on other new public endpoints | — | Flag |
| A8 | Secure cookies: session/auth cookies set `Secure`, `HttpOnly`, `SameSite` | cookie set without the flags; JWT in `localStorage` | Block |
| A9 | CSRF protection on state-changing endpoints that use cookie auth | `@csrf_exempt`, CSRF middleware disabled, GET that mutates | Block |

## Input and output

| # | Check | Look for | Level |
|---|---|---|---|
| I1 | Parameterized queries: no SQL/NoSQL built from input | f-string / `+` / `.format` / `%` into `execute`, `raw()`, `extra()`, `Sprintf` into `Query`; `$where`, unsanitized Mongo filters | Block |
| I2 | No command / template / path injection | `shell=True`, `os.system`, `exec`, `eval`, user input in template source, user input in file paths (`../`) | Block |
| I3 | Server-side validation: type, length, range, enum on every input; no mass assignment | validation only in frontend; `Model(**request.data)`, binding whole body to DB model | Block |
| I4 | Block XSS: output escaped; no raw HTML from input | `dangerouslySetInnerHTML`, `innerHTML`, `v-html`, `\|safe`, `mark_safe`, autoescape off | Block |
| I5 | Verify prices: amount, price, fee, discount, loan amount, quantity computed or checked server-side from DB | total/price taken from request body and charged/stored as-is | Block |
| I6 | Upload limits: max size, type allowlist (by content, not extension), server-generated filename, stored outside web root / private bucket | no size cap, user filename used in path, uploads served same-origin | Block |
| I7 | SSRF: server fetching a user-supplied URL uses an allowlist | `requests.get(user_url)` | Block |

## Data store

| # | Check | Look for | Level |
|---|---|---|---|
| D1 | Lock the database: not publicly reachable; no default/empty creds; app user is least-privilege, not superuser/root | DB port bound `0.0.0.0` or published in compose; firewall `0.0.0.0/0` on 5432/3306/27017/6379; `postgres`/`root` as app user | Block |
| D2 | Sensitive data (PII, tokens) encrypted at rest where repo convention requires; masked in UI/exports | — | Flag |

## Headers and CORS

| # | Check | Look for | Level |
|---|---|---|---|
| H1 | Restrict CORS: explicit origin allowlist | `*` with credentials, reflecting request `Origin`, allow-all in prod config | Block |
| H2 | Security headers on new apps/servers: CSP, `X-Content-Type-Options: nosniff`, `frame-ancestors`/`X-Frame-Options`, `Referrer-Policy`, HSTS | missing (unless proxy sets them) | Flag |

## Monitoring

| # | Check | Look for | Level |
|---|---|---|---|
| M1 | Log suspicious activity: failed logins, authz denials, rate-limit hits, admin actions, password/email/phone changes — event + actor id, no secrets/PII | new auth/admin flow with no audit log | Flag |

## Dependencies

| # | Check | Look for | Level |
|---|---|---|---|
| P1 | New dependency: maintained, no known CVE, pinned in lockfile | new dep, lockfile not updated, version range `*`/`latest` | Flag |
| P2 | Remove unused packages: dep added but never imported, or diff removed last use of a dep | — | Flag |

## Repo sweep (not per diff)

These need the whole repo or history, so the diff review can't settle them. Run on request ("security sweep", before a release) and when the diff touches dependency manifests. Report output with values masked.

| Check | Command (use what the repo has) |
|---|---|
| Scan git history for secrets | `gitleaks git <repo>` or `trufflehog git file://<repo>` |
| Update dependencies / known CVEs | `npm audit`, `pnpm audit`, `pip-audit`, `govulncheck ./...`, `osv-scanner -r <repo>` |
| Remove unused packages | `npx knip` / `npx depcheck` (JS), `deptry .` (Python), `go mod tidy -diff` (Go) |

## Leaked key found

Any secret found in the diff or history counts as **compromised**, even if the commit was never pushed or was later removed. The report tells the user, with the value masked:

1. **Revoke / rotate it at the provider first** — deleting the line or rewriting history does not un-leak it.
2. Then move it to env / secret manager and remove it from code.
3. History rewrite only if the user decides to; the reviewer never rewrites history or revokes keys itself.

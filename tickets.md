# Tickets: Backend App Restructure — BE6 (scripts → Django management commands)

BE6 of the App Restructure Refactor. Source spec: `scratch/backend-refactor/PRD-BE6.md`
(wayfinder effort `scratch/backend-refactor/`, issue 04). **Functional rewrite — NOT
pure-structural:** behavior changes are intended (ORM instead of raw SQL, `Decimal` instead of
`float`, `@transaction.atomic` instead of autocommit, `call_command` instead of subprocess), and the
collected test count **will** change. All 14 `scripts/*.py` become real `manage.py` commands in
`core/management/commands/`, with logic extracted into the owning app's `services/`; each command is a
thin wrapper. **Test decision:** commands are NOT tested this phase; services/parsing/views/serializers
are. Existing `create_user` + shopee/tiktok script-`run()` tests are re-pointed to the extracted
services (no coverage lost).

Work the **frontier**: any ticket whose blockers are all done. Ticket 1 sets the command+service+test
pattern the rest copy; once it lands, tickets 2–8 are all frontier and independent. One ticket = one
repo (backend) = one fresh session; clear context between tickets.

## BE6-1 — Scaffold `core/management/` + `core/services/`, port `create_user`

**Repo:** backend

**What to build:** `manage.py create_user --username <name> [--role --password --company]` works and
behaves byte-identically to the old `scripts/create_user.py` (idempotent re-runs, random-password
default, `is_staff` from role, company/profile get-or-create, the "role not synced for existing user"
note). This ticket establishes the pattern every later ticket copies: the `core/management/commands/`
home and a `core/services/user_service.py` that holds the logic, with the command as a thin wrapper.

**Blocked by:** None — can start immediately.

- [x] `core/management/__init__.py` and `core/management/commands/__init__.py` created; Django
      discovers `create_user` under `[core]` in `manage.py help`.
- [x] `create_user`'s user/company/profile logic moved verbatim (behavior-preserving) into
      `core/services/user_service.py`; the command's `handle()` only parses options and calls it.
- [x] `print()` → `self.stdout.write`; failures raise `CommandError` (non-zero exit).
- [x] `core/tests.py` re-pointed from `from scripts.create_user import run` to the new service; the 8
      existing scenarios preserved and green.
- [x] mypy + ruff clean, no new ignores. (Old `scripts/create_user.py` left in place — deleted in BE6-10.)

## BE6-2 — Shopee sync commands (`shopee_sync_orders`, `shopee_sync_stock`)

**Repo:** backend

**What to build:** Both Shopee sync jobs run as `manage.py shopee_sync_orders [--shop-id --hours]`
and `manage.py shopee_sync_stock`, preserving current per-shop behavior and the `ShopeeSyncLog`
create→running→success/failed→finished lifecycle. The per-active-shop iteration + SyncLog lifecycle
currently in each script's `run()` moves into a shopee service method (beside the existing
`ShopeeOrderSyncer` / `ShopeeStockSyncService`), so the command is thin.

**Blocked by:** BE6-1.

- [x] `shopee_sync_orders` / `shopee_sync_stock` commands in `core/management/commands/`, thin over a
      shopee service that owns the all-active-shops loop + SyncLog lifecycle; existing syncer classes reused.
- [x] Options preserved: `--shop-id`, `--hours` on orders; none on stock.
- [x] The sync-related shopee `run()` tests in `apps/marketplace/shopee/tests.py` re-pointed to the
      service method and green (marketplace client stays mocked).
- [x] mypy + ruff clean.

## BE6-3 — Shopee product commands (`shopee_match_products`, `shopee_push_products`, `shopee_update_prices`, `shopee_update_products`)

**Repo:** backend

**What to build:** The four Shopee product-ops jobs run as `manage.py <cmd>`, each thin over the
existing `ShopeeProductMatchService` / `ShopeeProductPushService` / update services. Any per-shop or
logging orchestration in the scripts' `run()` moves into a shopee service so the commands stay thin.

**Blocked by:** BE6-1.

- [x] All four commands in `core/management/commands/`, delegating to the existing product services;
      options preserved per each current script.
- [x] The remaining product-ops `run()` tests in `apps/marketplace/shopee/tests.py` re-pointed to
      services and green.
- [x] mypy + ruff clean.

## BE6-4 — TikTok sync commands (`tiktok_sync_orders`, `tiktok_sync_stock`)

**Repo:** backend

**What to build:** Both TikTok sync jobs run as `manage.py tiktok_sync_orders [--shop-id --hours]`
and `manage.py tiktok_sync_stock`, preserving current behavior and the `TikTokSyncLog` lifecycle. The
all-active-shops loop + SyncLog lifecycle moves into a tiktok service (beside `TikTokOrderSyncer` /
`TikTokStockSyncer`).

**Blocked by:** BE6-1.

- [x] Both commands thin over a tiktok service owning the loop + SyncLog lifecycle; existing syncers reused.
- [x] Options preserved: `--shop-id`, `--hours` on orders.
- [x] The 2 tiktok `run()` test blocks in `apps/marketplace/tiktok/tests.py` re-pointed and green
      (client mocked).
- [x] mypy + ruff clean.

## BE6-5 — `import_master_data` importer rewrite

**Repo:** backend

**What to build:** `manage.py import_master_data --file <path> [--company]` imports the master-data
workbook (products, variants, options, warehouse bootstrap) through the Django ORM and the catalog
(+ inventory) service layer — replacing the raw `psycopg`/`DB_PARAMS` + raw-SQL script. Money/qty
parsed as `Decimal`; multi-table writes `@transaction.atomic`; company resolved from `--company`
(default `"Mirako"`); hardcoded `EXCEL_PATH` gone.

**Blocked by:** BE6-1.

- [x] Parsing (header detection, column mapping, Decimal/date parsing, variant option building) split
      into pure functions; persistence in a catalog service consuming parsed records; command opens the
      workbook and wires file→parse→service.
- [x] No raw `psycopg`, no `DB_PARAMS`, no `float`/`safe_float`, no `EXCEL_PATH` in the new code;
      `--file` required; `bulk_create`/`bulk_update`, no ORM-in-loop.
- [x] Service + parsing tested on in-memory rows (happy path, missing/invalid column, malformed
      number/date, blanks, duplicates, decimal precision) — no `.xlsx` fixture on disk. Command untested.
- [x] mypy + ruff clean.

## BE6-6 — `import_purchase_orders` importer rewrite

**Repo:** backend

**What to build:** `manage.py import_purchase_orders --file <path> [--company]` imports the PO
workbook through the purchasing service layer, same rewrite discipline as BE6-5 (ORM, `Decimal`,
atomic, pure-parse/persist split, `--file`/`--company`). Reuses existing purchasing PO logic rather
than re-implementing it.

**Blocked by:** BE6-1.

- [x] Raw SQL → purchasing ORM/service; PO date/column/exchange-rate/SKU-validity parsing as pure fns;
      persistence via purchasing service.
- [x] No `psycopg`/`DB_PARAMS`/`float`/`EXCEL_PATH`; `--file` required; efficiency rules honored.
- [x] Service + parsing tested on in-memory rows (incl. decimal precision on `total_amount`/`shipping`
      — the class of value the old split bug corrupted). Command untested.
- [x] mypy + ruff clean.

## BE6-7 — `import_sales` importer rewrite

**Repo:** backend

**What to build:** `manage.py import_sales --file <path> [--company]` imports the sales-order
workbook through the sales service layer, reusing the existing FIFO consumption
(`apps/sales/services/cogs_consumption.py`) rather than the script's own `consume_fifo`. Same rewrite
discipline as BE6-5.

**Blocked by:** BE6-1.

- [x] Raw SQL → sales ORM/service; order-date/number parsing as pure fns; FIFO consumption delegated
      to the existing sales service, not re-implemented.
- [x] No `psycopg`/`DB_PARAMS`/`float`/`safe_float`/`EXCEL_PATH`; `--file` required.
- [x] Service + parsing tested on in-memory rows (happy path, zero/duplicate qty, decimal precision,
      FIFO effects, missing columns). Command untested.
- [x] mypy + ruff clean.

## BE6-8 — `import_cash_transactions` importer rewrite

**Repo:** backend

**What to build:** `manage.py import_cash_transactions --file <path> [--company]` imports cash
transactions through the finance service layer, same rewrite discipline as BE6-5.

**Blocked by:** BE6-1.

- [x] Raw SQL → finance ORM/service; parsing as pure fns; persistence via finance service.
- [x] No `psycopg`/`DB_PARAMS`/`float`/`EXCEL_PATH`; `--file` required.
- [x] Service + parsing tested on in-memory rows (happy path, decimal precision, malformed rows).
      Command untested.
- [x] mypy + ruff clean.

## BE6-9 — `migrate_all_mirako` orchestrator command

**Repo:** backend

**What to build:** `manage.py migrate_all_mirako [--file/--company passthrough, --skip-files, step
flags]` runs the full Mirako pipeline in-process, invoking the other commands via
`django.core.management.call_command()` instead of `subprocess.run(["uv","run","python",...])`. Its
own steps (reset, seed user, product links, PO-tracker enrich, file attach, split deliveries,
reconciliation) call services; one-shot-only steps (e.g. reset) stay explicit/guarded.

**Blocked by:** BE6-1, BE6-5, BE6-6, BE6-7, BE6-8.

- [x] No `subprocess`/`SCRIPTS_DIR`; sub-steps run via `call_command`, threading `--file`/`--company`.
- [x] Orchestrator-owned step logic extracted into a `core` service; command thin.
- [x] Split-PO logic uses `Decimal` (the *data* correction for the 11 already-corrupted POs stays
      deferred — out of scope, per spec).
- [x] Service-layer steps tested where they carry logic; command untested. mypy + ruff clean.

## BE6-10 — Delete `scripts/` + final grep gate

**Repo:** backend

**What to build:** The landing invariant: `mini-erp-backend/scripts/` is removed entirely and every
job runs only as `manage.py <cmd>`. Nothing references the old scripts anymore.

**Blocked by:** BE6-1, BE6-2, BE6-3, BE6-4, BE6-5, BE6-6, BE6-7, BE6-8, BE6-9.

- [x] `mini-erp-backend/scripts/` deleted.
- [x] `grep -rnE "from scripts|import scripts" mini-erp-backend --include=*.py` (excl. `__pycache__`) →
      **zero hits**.
- [x] `grep -rnE "psycopg\.connect|DB_PARAMS|safe_float|float\(|EXCEL_PATH" mini-erp-backend/core/management mini-erp-backend/apps/*/services`
      → **zero hits**. (Two `int(float(...))` quantity parses in inventory/sourcing services → `int(Decimal(...))`.)
- [x] `manage.py help` lists all 14 commands under `[core]`; full `uv run pytest` green; mypy + ruff clean.
      (4 `*_parser` modules relocated to new `core/parsers/` package so help lists exactly 14.)

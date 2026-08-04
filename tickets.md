# Tickets: PO advance-to-ORDERED currency gate

Bug found while diagnosing a "PO create item validation" report: `check_purchase_order_requirements()`
(backend) and its frontend mirror `StatusAdvanceModal.REQUIRED_FIELDS.ORDERED` both gate the DRAFT →
ORDERED transition on `exchange_rate`, `supplier_name`, `invoice_number`, etc. — but never on
`currency`. Since order-line prices (`unit_price_foreign`, `delivery_fee`) are meaningless without
knowing which currency they're denominated in, a PO can reach ORDERED with an exchange rate set but no
defined currency. Two linked, per-repo tickets (frontend `Blocked by:` backend, sharing the same
required-field contract). Branch for both: `fix/po-ordered-requires-currency`.

## CURR-1 — Backend: require `currency` to advance a PO to ORDERED ✅ Done (backend `f1edf3d`)

**Repo:** backend

**Blocked by:** None.

**What to build:** Add `currency` to the ORDERED-transition requirements list in
`check_purchase_order_requirements()` (`apps/purchasing/services/purchasing_service.py`), mirroring the
existing `exchange_rate` entry (same "Financial Setup" section, same `_present()` field-nullability
check — `currency` is a plain nullable `CharField`, not in `zero_valid_fields`, so no special-casing
needed).

- [x] `currency` added as a required field for `POStatus.ORDERED` in `check_purchase_order_requirements`,
      alongside `exchange_rate` in "Financial Setup".
- [x] `test_check_po_requirements_ordered_missing` asserts `"currency"` is in the missing-fields set for
      a bare DRAFT PO.
- [x] `test_check_po_requirements_ordered_all_present` (and every other fixture that builds a
      fully-present ORDERED-ready PO and expects success: `test_draft_to_ordered_allows_zero_delivery_fee`,
      `test_received_qty_cannot_be_filled_if_status_not_shipped_or_delivered`,
      `test_cannot_change_ordered_qty_from_draft_to_ordered`, `test_status_history_created_on_advance`)
      updated to set `currency="USD"` so they still exercise "all requirements met" rather than newly
      failing on the added field.
- [x] `uv run --directory mini-erp-backend pytest` fully green (full suite, not just `apps/purchasing`).
- [x] mypy clean (`--config-file mypy.ini`), ruff check + format clean, no new ignores.

## CURR-2 — Frontend: surface a currency selector in the Advance-to-ORDERED modal ✅ Done (frontend `29bd728`)

**Repo:** frontend

**Blocked by:** CURR-1 (soft — shares the same required-field contract so the modal's red/green
indicator matches what the backend's `check_transition` endpoint actually reports; re-verify against
the live endpoint rather than assuming the field list).

**What to build:** `StatusAdvanceModal.tsx`'s `REQUIRED_FIELDS.ORDERED` list must include `currency`,
rendered as a select (not a bare text `Input` — `FieldConfig.inputType` currently has no `"select"`
variant) so the user picks from the same currency set already defined once in
`PurchaseOrderDetail/headerFieldConfig.ts` (`HEADER_FIELD_CONFIG.currency.options`) — reuse that list,
don't duplicate it. Follow the existing `Select`/`SelectTrigger`/`SelectValue`/`SelectContent` pattern
already used for the same field in `EditableInfoItem.tsx` (incl. its
`data-testid="currency-select-trigger"` convention, for test consistency with
`PurchaseOrderDetailPage.test.tsx`'s existing currency-select assertions).

- [x] `FieldConfig.inputType` extended with `"select"` (+ optional `options`); `REQUIRED_FIELDS.ORDERED`
      gains a `currency` entry sourced from `HEADER_FIELD_CONFIG.currency.options`.
- [x] The field-rendering branch in the modal body renders a `Select` (with the `currency-select-trigger`
      test id) when `inputType === "select"`, alongside the existing text/number/date/file branches.
- [x] The `useEffect` that seeds `formValues` from the current PO, and `allMissingFilled`, both already
      operate generically on `cfg.field` / `formValues[f]` — confirm they need no special-casing for the
      select field (read-through, don't just assume).
- [x] Tests added to `pages/purchasing/__tests__/StatusAdvanceModal.test.tsx` for `targetStatus="ORDERED"`
      covering: currency select renders; red missing-indicator when `currency` is absent and reported
      missing by `check_transition`; Confirm stays disabled until a currency is chosen; Confirm enables
      after selecting one (mirror the existing SHIPPED text-field tests' structure).
- [x] Test-first (red → green): write the failing test against current behavior before adding the field.
- [x] `npm run test && npm run type-check && npm run lint` all clean (frontend validation gate) — 0 new
      lint errors (pre-existing baseline errors in unrelated files are not this ticket's concern).
- [x] No new dependencies.

# Tickets: Backend App Restructure — BE10–BE13b (test-split tail)

The final five phases of the App Restructure Refactor's test-split pass (BE7–BE13b). Each phase
reorganizes one app's flat `tests.py` into a `tests/` **package** split by the layer each test
exercises, moves `factories.py` into that package, and repoints every cross-app importer. Source
specs: `scratch/backend-refactor/PRD-BE10.md` … `PRD-BE13.md` + `PRD-BE13b.md` (wayfinder effort
`scratch/backend-refactor/`, issue 05); recipe `scratch/backend-refactor/PRD-BE7.md`.

**Pure reorganization — NOT a functional change:** no test is added, removed, renamed, or changed in
behavior; no production code, model, serializer, service, migration, or API URL changes. Each phase's
per-app collected count **must not change**, and the full-suite count stays **748** throughout.

Frontier: BE3–BE11 are committed (BE11 backend `c3817f6`), so **BE12 is unblocked and ready**. The map
records **no hard cross-phase dependency** — each phase re-greps its importers live at build time — but
these tickets are sequenced as a **soft chain** (BE10 → BE11 → BE12 → BE13 → BE13b) so every importer
list matches its PRD's stated expectation. Two soft "compounding repoint" chains motivate the order:
BE10 repoints `apps/finance/factories.py`, which BE11 then moves; BE13b repoints
`apps/marketplace/shopee/tests.py`, which BE12 moves. Running in order keeps each phase's grep honest.

One ticket = one repo (backend) = one fresh `/orchestrate-ticket` session. Work the frontier top to
bottom; clear context between tickets. **BE13b runs last** — its completion check (no flat `tests.py`
remains: `find apps -maxdepth 3 -name tests.py` returns nothing) is the terminal proof the whole
BE7–BE13b split pass, and the refactor's backend track, is done.

## BE10 — Split `apps/sales/tests.py` into `apps/sales/tests/` package ✅ Done (backend `e139c3a`)

**Repo:** backend

**Blocked by:** None — BE3–BE9 all committed (BE9 `d67f281`). Frontier, ready now.

**What to build:** Reorganize sales's flat `tests.py` (1,606 lines, 71 collected tests, 10 classes —
sales-order API, order/COGS-consumption/return/lifecycle service logic, the sales parser, and the
import service) into a `tests/` package split by the layer each test exercises, move factories into
the package, and repoint every cross-app import of sales factories — with the suite collecting the
exact same 71 sales tests (748 full) and staying fully green. Sales has **no** migration/schema class,
so **no `test_migrations.py`**.

- [x] `apps/sales/tests/` package created with `__init__.py`; the 10 classes routed by layer:
      `test_views.py` (`SalesOrderAPITest`, `CompanyScopedViewsTest`, `SalesOrderDateFilterTest`),
      `test_services.py` (`SalesOrderServiceTest`, `CogsConsumptionServiceTest`,
      `SalesReturnServiceTest`, `SalesOrderFullLifecycleTest`, `EdgeCaseSalesTests`, `SalesParserTest`,
      `SalesImportServiceTest`). `test_models.py` / `test_serializers.py` only if a class cleanly
      belongs — omit rather than leave empty. Class + method names preserved verbatim; only the file
      portion of each node ID changes. Confirm routing against the live file.
- [x] `apps/sales/factories.py` → `apps/sales/tests/factories.py` (no internal string self-reference).
- [x] All cross-app imports of `apps.sales.factories` repointed to `apps.sales.tests.factories`
      (re-grep live): `apps/inventory` tests, `apps/finance/tests.py`, and `apps/finance/factories.py`
      — the last is a **non-test** file that chains through sales factories; repoint it too (this
      repoint travels unchanged into BE11).
- [x] Old `apps/sales/tests.py` deleted (no re-export shim).
- [x] **Invariant:** `pytest apps/sales --collect-only -q` == `71 tests collected` after the split;
      full-suite `--collect-only` total unchanged at `748`.
- [x] `uv run --directory mini-erp-backend pytest` fully green (incl. every repointed app).
- [x] mypy clean (`--config-file mypy.ini`), ruff check + format clean, no new ignores.

## BE11 — Split `apps/finance/tests.py` into `apps/finance/tests/` package ✅ Done (backend `c3817f6`)

**Repo:** backend

**Blocked by:** BE10 (soft — BE10 repoints `apps/finance/factories.py`, which this phase then moves;
re-grep live regardless).

**What to build:** Reorganize finance's flat `tests.py` (869 lines, 49 collected tests, 10 classes —
AP/report/stock-report service logic, AP/AR API, cash-transaction parser/import/API, company-scoped
views, edge cases) into a `tests/` package split by layer, and move factories into the package — with
the suite collecting the exact same 49 finance tests (748 full) and staying fully green. Finance has
**no** migration/schema class, so **no `test_migrations.py`**.

- [x] `apps/finance/tests/` package created with `__init__.py`; the 10 classes routed by layer:
      `test_views.py` (`AccountsPayableAPITest`, `AccountsReceivableAPITest`, `CompanyScopedViewsTest`,
      `CashTransactionAPITest`), `test_services.py` (`AccountsPayableServiceTest`, `ReportServiceTest`,
      `StockReportServiceTest`, `EdgeCaseFinanceTests`, `CashTransactionParserTest`,
      `CashTransactionImportServiceTest`). `test_models.py` / `test_serializers.py` omitted (no class
      cleanly belongs). Names preserved verbatim. Routing confirmed against the live file.
- [x] `apps/finance/factories.py` → `apps/finance/tests/factories.py` (git rename, 100% identical).
      **0 external importers** — repointed only the self-import. (The inbound imports finance's
      `factories.py` makes to purchasing/sales factories were handled by BE9/BE10, not here.)
- [x] Old `apps/finance/tests.py` deleted (no re-export shim).
- [x] **Invariant:** `pytest apps/finance --collect-only -q` == `49 tests collected` after; full-suite
      total unchanged at `748`.
- [x] `uv run --directory mini-erp-backend pytest` fully green (748 passed).
- [x] mypy clean, ruff check + format clean, no new ignores.

## BE12 — Split `apps/marketplace/shopee/tests.py` into `shopee/tests/` package ✅ Done (backend `e5abf8d`)

**Repo:** backend

**Blocked by:** BE11 (soft — recommended order only; re-grep live).

**What to build:** Reorganize shopee's flat `tests.py` (2,219 lines, 82 collected tests, 22 classes —
the most layer-diverse file in the tail: webhook/shop/refresh-token API, order sync, the Shopee HTTP
**client**, utils, stock-sync service + its log model, product match/push/update, price sync, order
management, a management-command test) into a `tests/` package split by layer — with the suite
collecting the exact same 82 shopee tests (748 full) and staying fully green. **A domain module is
explicitly sanctioned** here (the BE7 `test_migrations.py` precedent generalizes): the Shopee
HTTP-client classes may go in a dedicated `test_client.py`, and the management-command test in
`test_commands.py`, rather than being forced into `test_services.py`. Shopee has **no** migration/
schema class, so **no `test_migrations.py`**.

- [x] `apps/marketplace/shopee/tests/` package created with `__init__.py`; the 22 classes routed by
      layer: `test_views.py` (`ShopeeWebhookAPITest`, `ShopeeShopAPITest`, `ShopeeRefreshTokenTest`),
      `test_services.py` (order-sync, stock-sync, product match/push/update, price-sync, order-mgmt
      classes + `TestShopeeManagementCommand` folded in — tests service orchestration, not a command
      object, so no `test_commands.py`), `test_client.py` (Shopee client sign/build-url/get/
      refresh-token/auto-refresh + `ShopeeUtilsTest`), `test_models.py` (`TestShopeeStockSyncLogModel`).
      Names preserved verbatim; routing confirmed against the live file.
- [x] `apps/marketplace/shopee/factories.py` → `apps/marketplace/shopee/tests/factories.py` (git
      rename R100). **0 external importers** — repointed only the self-import. (Shopee's inbound imports
      of inventory/purchasing factories were repointed by BE8/BE9.)
- [x] Old `apps/marketplace/shopee/tests.py` deleted (no re-export shim).
- [x] **Invariant:** file before (`pytest apps/marketplace/shopee/tests.py --collect-only -q` == `82`)
      and subpackage after (`pytest apps/marketplace/shopee --collect-only -q` == `82`) both hold.
      Full-suite total unchanged at `748`.
- [x] `uv run --directory mini-erp-backend pytest` fully green (748 passed).
- [x] mypy clean, ruff check + format clean, no new ignores.

## BE13 — Split `apps/marketplace/tiktok/tests.py` into `tiktok/tests/` package

**Repo:** backend

**Blocked by:** BE12 (soft — mirror its module choices so the two marketplace sub-apps read
identically; re-grep live).

**What to build:** Reorganize tiktok's flat `tests.py` (303 lines, 13 collected tests, 6 classes —
webhook/shop/refresh-token API, order sync, utils, sync service; the smallest file in the tail and the
direct TikTok mirror of shopee) into a `tests/` package split by layer, mirroring BE12's shopee
treatment — with the suite collecting the exact same 13 tiktok tests (748 full) and staying fully
green. **No `test_migrations.py`** (no migration/schema class).

- [x] `apps/marketplace/tiktok/tests/` package created with `__init__.py`; the 6 classes routed:
      `test_views.py` (`TikTokWebhookAPITest`, `TikTokShopAPITest`, `TikTokRefreshTokenTest`),
      `test_services.py` (`TikTokOrderSyncTest`, `TestTikTokSyncService`), and `TikTokUtilsTest` in
      `test_client.py` or `test_services.py` — **match BE12's shopee choice** so the sub-apps stay
      structurally parallel. Given only 6 classes, a single `test_services.py` absorbing utils is
      acceptable if a separate `test_client.py` feels over-split. Names preserved verbatim.
- [x] `apps/marketplace/tiktok/factories.py` → `apps/marketplace/tiktok/tests/factories.py`. **0
      external importers** — repoint only the self-import. (tiktok's inbound inventory-factory import
      was repointed by BE8.)
- [x] Old `apps/marketplace/tiktok/tests.py` deleted (no re-export shim).
- [x] **Invariant:** measure the **file** before (`pytest apps/marketplace/tiktok/tests.py
      --collect-only -q` == `13`) and the **subpackage** after (`pytest apps/marketplace/tiktok
      --collect-only -q` == `13`) — never the `apps/marketplace` parent. Full-suite total unchanged
      at `748`.
- [x] `uv run --directory mini-erp-backend pytest` fully green.
- [x] mypy clean, ruff check + format clean, no new ignores.

## BE13b — Split the `apps/marketplace` app-level `tests.py` into `apps/marketplace/tests/` package ✅ Done (backend `59cccbf`)

**Repo:** backend

**Blocked by:** BE13 (soft) — and note BE13b repoints `apps/marketplace/shopee/tests.py`, which BE12
moves into shopee's package; run after BE12 so the grep matches. **Runs last** in the whole pass.

**What to build:** Reorganize the marketplace **app-level** flat `tests.py` (517 lines, 33 collected
tests, 5 classes — business-entity and company-marketplace service logic, their API tests, and a
migration-graph regression guard; created by BE4 when `CompanyMarketplace`/`BusinessEntity`/
`Marketplace` moved into the marketplace app) into a `tests/` package split by layer — **not** the
`shopee/` or `tiktok/` subpackages (those are BE12/BE13). The app-level `tests/` package is the
intended sibling of the sub-app packages. Suite collects the exact same 33 tests (748 full) and stays
fully green.

- [x] `apps/marketplace/tests/` package created with `__init__.py`; the 5 classes routed by layer:
      `test_views.py` (`TestCompanyMarketplaceAPI`, `TestBusinessEntityAPI`), `test_services.py`
      (`TestBusinessEntityService`, `TestCompanyMarketplaceService`), `test_migrations.py`
      (`MigrationGraphOrderingRegressionTests` — its own module, per BE7). Names preserved verbatim.
- [x] `apps/marketplace/factories.py` → `apps/marketplace/tests/factories.py`. Its internal
      `SubFactory("apps.catalog.tests.factories.ProductFactory")` string points at catalog (already
      correct post-BE7) and does **not** change — there is no self-referential `apps.marketplace.
      factories` string to update.
- [x] All cross-app imports of `apps.marketplace.factories` repointed to `apps.marketplace.tests.
      factories` (re-grep live): `apps/catalog/tests/factories.py` (a non-test factories module inside
      catalog's test package) and `apps/marketplace/shopee/tests.py` (now inside shopee's package
      post-BE12) — **2 external files**.
- [x] Old `apps/marketplace/tests.py` deleted (no re-export shim).
- [x] **Invariant:** measure the **app-level file** before (`pytest apps/marketplace/tests.py
      --collect-only -q` == `33`) and the **new package** after (`pytest apps/marketplace/tests
      --collect-only -q` == `33`) — never the `apps/marketplace` parent (128 total). Full-suite total
      unchanged at `748`.
- [x] **Completion check:** `find apps -maxdepth 3 -name tests.py` returns **nothing** — every app's
      tests are now a `tests/` package. Terminal proof the BE7–BE13b split pass is done.
- [x] `uv run --directory mini-erp-backend pytest` fully green (incl. repointed importers).
- [x] mypy clean, ruff check + format clean, no new ignores.

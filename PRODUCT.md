# PRODUCT.md — mini-erp Product Context

This file contains the business context, product vision, domain rules, and known edge cases.
Read this alongside CLAUDE.md before planning or implementing any feature.

---

## The Business

The owner runs an Indonesian e-commerce business sourcing products from international
suppliers (China, USA, Europe) and selling on Shopee and TikTok Shop. The core problem:
everything is fragmented — stock, orders, financials, and supplier purchases all live in
separate places with no single source of truth.

**mini-erp is the central nervous system that connects all of it.**

---

## Product Modules & Vision

### 1. Purchase Order (PO) Management

**What it must do:**
- Create POs for suppliers (local and international, multi-currency)
- Track PO status: `DRAFT → ORDERED → SHIPPED → DELIVERED → COMPLETED`
- Support partial receiving — goods can arrive in multiple shipments against one PO
- Each PO line item records the exact unit cost (landed cost in original currency)
- On delivery, PO automatically pushes received stock into the warehouse
- Every PO receipt creates a FIFO "batch" — cost price is locked at that batch level
- Store exchange rate at time of receipt for multi-currency POs (USD, CNY, EUR → IDR)

**Key rules:**
- A PO can be partially received multiple times (split shipments)
- FIFO batch is created per receipt, not per PO
- Exchange rate is stored at the moment of receipt, never recalculated retroactively

---

### 2. Inventory & Stock Management

**What it must do:**
- Multi-warehouse stock tracking
- Every stock movement has: reason, timestamp, reference, optional note
- Movement reasons: `PO_RECEIPT | SALE | ADJUSTMENT | RETURN | TRANSFER`
- FIFO cost tracking — stock consumed in the order it was received
- Each FIFO batch stores: SKU, quantity, unit cost, PO reference, date received
- Stock adjustments are allowed but must be logged with reason
- Refunds/returns: returned stock re-enters as a new FIFO batch at original cost
- Low stock alerts and reorder point tracking per SKU per warehouse

**Key formula:**
```
available_qty = max(0, physical_qty - checkout_qty)
```

**Marketplace visibility:**
- Only warehouses with `is_marketplace_visible=True` count for Shopee/TikTok sync

---

### 3. Omnichannel Order Management

**What it must do:**
- Ingest orders from Shopee and TikTok Shop via API/webhook
- Manual order entry for POS / offline sales
- Unified order list across all channels with status tracking
- Order fulfillment triggers stock deduction (FIFO)
- Refund workflow: reverse stock deduction, re-enter batch at original cost,
  flag for financial reversal

**Sales order status machine:**
```
PENDING → CONFIRMED → SHIPPING → DELIVERED → COMPLETED → RETURNED
```

- `CONFIRMED` → deducts stock, consumes FIFO COGS, creates outbound StockMovement
- `COMPLETED` → creates AccountsReceivable
- `CANCELLED` → restores stock, reverses COGS
- `RETURNED` → partial FIFO reversal (LIFO order), restores stock, updates AR

---

### 4. Marketplace Sync (Shopee & TikTok Shop)

**What it must do:**
- After PO completion → push updated stock levels to Shopee and TikTok
- After each sale → decrement stock → sync remaining stock to both platforms
- After stock adjustment → sync to marketplaces
- Track sync status per SKU per platform: `SYNCED | PENDING | FAILED`

**Non-negotiable rules:**
- Sync failures must NEVER block internal transactions
- Use fire-and-forget pattern wrapped in try/except
- Queue and retry failed syncs
- ERP is always the source of truth — marketplace is eventual consistency

---

### 5. Chat Integration

**What it must do:**
- Unified inbox: Shopee chat + TikTok Shop chat in one place
- Respond to buyer messages without switching seller centers
- Link conversations to orders for context

---

### 6. Financial Management & Reporting

**Journal entries (auto-generated on every stock movement):**

| Event | Debit | Credit |
|---|---|---|
| PO Receipt | Inventory | Accounts Payable |
| Sale | COGS (FIFO cost) | Inventory |
| Sale | Accounts Receivable | Revenue |
| Stock Adjustment (positive) | Inventory | Inventory Adjustment |
| Stock Adjustment (negative) | Inventory Adjustment | Inventory |
| Refund/Return | Reverse sale entries | — |

**Reports (follow owner-provided templates exactly):**
- **Income Statement**: Revenue → COGS → Gross Profit → Operating Expenses → Net Profit
- **Balance Sheet**: Assets → Liabilities → Equity
- **Stock Movement Report**: SKU, date, type, qty in/out, running balance, reference, notes

**Report filters:** date range, warehouse, channel, SKU

**FIFO COGS rule:** calculated at moment of sale (real-time), never end-of-period.

**Payment status machine:**
```
UNPAID → PARTIAL → PAID
```
- Over-payment guard: `record_payment()` must reject payments exceeding outstanding balance

---

## Known Edge Cases — Handle These Explicitly

Every feature touching these areas must explicitly handle them:

| Edge Case | Rule |
|---|---|
| Partial PO receiving | Stock and FIFO batches update on each partial receipt, not only on completion |
| Split shipments | Multiple receipts against one PO — each receipt = one FIFO batch |
| Stock goes negative (oversell) | Flag immediately, prevent if possible, force-log with reason if unavoidable |
| Refund after FIFO batch fully consumed | Use weighted average cost as fallback COGS |
| Marketplace sync lag | Internal state is always authoritative; marketplace is eventual |
| Multi-currency POs | Store in original currency (USD/CNY/EUR), convert to IDR at receipt using stored exchange rate |
| Manual stock adjustment vs pending orders | Warn user before applying if there are pending orders for the same SKU |
| Duplicate marketplace orders | Idempotency key per order ID per platform — never create duplicate SOs |
| Token expiry (Shopee/TikTok) | Auto-refresh 10 minutes before expiry; queue sync if refresh fails |

---

## Current Build Status

### Data Migration (Google Sheets → mini-erp)
| Phase | Goal | Status | Notes |
|---|---|---|---|
| 1 | DB audit & reset | ✅ Done | All tables cleaned for fresh import |
| 2 | Master data import | ✅ Done | Products + variants from FinOps Master SKU sheets |
| 3 | Purchase order import | ✅ Done | 14 POs, 491 details, FIFO batches, StockMovements, 7,675 stock units |
| 4 | Sales order import | ✅ Done | 4,713 SalesOrders, 5,498 items, FIFO consumed; 41 variants with negative stock (data gap, known) |
| 5 | CashTransaction backend | ✅ Done | Already existed — model, viewset, migration |
| 6 | Cash Ledger frontend | ✅ Done | Already existed — /finance/cash-ledger page |
| 7 | Cash transaction import | ✅ Done | 278 records, INFLOW 909M IDR, OUTFLOW 856M IDR, net +53M IDR |
| 8 | PO file attachments from opex docs zip | ✅ Done | 12 PDFs uploaded to R2 and attached to HIST POs; HIST-2025-002 + HIST-2026-007 have no PDF |
| 9 | End-to-end reconciliation | ✅ Done | All 10 checks PASS: 14 HIST POs, 491 details, 491 FIFO, 4,713 SOs, 278 cash txns, 12 PDF attachments, net +53M IDR |

### Backend — `mini-erp-backend/`
| Module | Status | Notes |
|---|---|---|
| `core` | ✅ Done | DefaultModel, Company, RBAC, MarketplaceConnection |
| `apps/inventory` | ✅ Done | FIFO, StockMovement, multi-warehouse |
| `apps/purchasing` | ✅ Done | PO status machine, AP creation |
| `apps/sales` | ✅ Done | SO status machine, FIFO consumption, returns |
| `apps/finance` | ✅ Done | AP/AR, payment recording |
| `apps/omnichannel` | ✅ Done | Shopee Phases 1–9 complete, 107 tests passing. TikTok not started. |

### Shopee Integration
| Phase | Status | Notes |
|---|---|---|
| Phase 1 — ShopeeClient + Auth | ✅ Done | HMAC-SHA256, auto token refresh |
| Phase 2 — ShopeeStockSyncLog model | ✅ Done | |
| Phase 3 — ShopeeStockSyncService + inventory post-hook | ✅ Done | |
| Phase 4 — Management command + PO DELIVERED sync | ✅ Done | |
| Phase 5A — Pull & match shopee_item_id / shopee_model_id | ✅ Done | |
| Phase 5B — Push product ERP → Shopee | ✅ Done | |
| Phase 6 — Product update sync | ✅ Done | |
| Phase 7 — Pricing sync (ERP → Shopee) | ✅ Done | |
| Phase 8 — Order webhook + company isolation | ✅ Done | |
| Phase 9 — Manage order (shipping label + source_platform) | ✅ Done | 107 tests passing |

### Sourcing Import Auto-Finalize + SKU Generation
| Phase | Scope | Status | Notes |
|---|---|---|---|
| Phase 1 — Draft removal, dim fields, ColorAbbreviation, template redesign, parse/import update | Backend | ✅ Done | 285 tests passing; draft lines removed; SourcingPoolItem gains dim+lifecycle fields; new template with dim columns; parse returns soft detections |
| Phase 2 — CompanyProductSequence, add-pool-items endpoint, SKU generation | Backend | ✅ Done | 34 tests passing; conditional product SKU trigger (migration 0024); SourcingProductService with Track A/B; add-pool-items + resolve-sku-conflicts endpoints |
| Phase 3 — Unified upload flow, Browse Pool modal, remove draft UI | Frontend | ✅ Done | SourcingImportWizard + BrowsePoolModal + ColorAbbreviationsPage; 352 tests passing |

### Stateless Sourcing Refactor
| Phase | Scope | Status | Notes |
|---|---|---|---|
| Phase 1 — Remove SourcingPool/SourcingPoolItem DB relay, add import-and-add + resolve-sourcing-conflicts endpoints | Backend | ✅ Done | 580 tests passing; SourcingRow dataclass replaces DB model; Track A/B SKU logic preserved; supplier/PO company-scoping returns 404 |
| Phase 2 — Wizard calls stateless endpoints directly, remove Browse Pool UI entirely | Frontend | ✅ Done | SourcingImportWizard uses single useImportAndAdd call; BrowsePoolModal + useSourcingPoolItems deleted; 339/340 tests passing (1 pre-existing unrelated failure) |

Note: supersedes the Browse Pool modal added in "Sourcing Import Auto-Finalize" Phase 3 above — that DB-relay flow is now fully removed.

### App Restructure Refactor

Pure structural refactor across both repos — see `big_plan_refactor.md`. No product behavior changes. 17 phases total (13 backend, 4 frontend) on `refactor/app-restructure` branches. The backend split pass (BE7–BE13b) is complete; the **type-first frontend upgrade** (a further 21 behavior-preserving tickets — enforced layer boundaries, normalized data/error shapes, shared primitives, form + state conventions; see `scratch/frontend-refactor/PRD.md` + `tickets.md`) now extends the frontend track on the same branch.

| Phase | Scope | Status | Notes |
|---|---|---|---|
| BE1 — Scaffold apps/catalog, move Category/Product/ProductPhoto/ProductVariant/ProductVariantMarketplace | Backend | ✅ Done | 608 tests passing (73 catalog + 118 inventory, redistributed from original 191); table names unchanged; migration graph verified reversible; mypy/ruff clean |
| BE2 — master_ table renames (6 tables) | Backend | ✅ Done | 616 tests passing (612 baseline + 4 new); 3 migration-graph ordering gaps found and fixed (forward-replay, rollback, tiktok/warehouse) via new dependency edges + 2 MigrationGraphOrderingRegressionTests; new state-only proxy migration for inventory.ProductVariant compatibility shim; 1 stale table name fixed in migrate_all_mirako_kids.py; mypy/ruff clean |
| BE3 — Move Supplier + ProductSupplier to purchasing | Backend | ✅ Done | 618 tests passing (616 baseline + 2 new MigrationGraphOrderingRegressionTests; relocated Supplier/ProductSupplier API tests net-zero); models/serializers/viewsets/routes/admin/factories moved inventory→purchasing, PurchaseOrder.supplier now intra-app FK; physical tables verified & pinned db_table="inventory_supplier"/"inventory_productsupplier" (PRD originally had wrong names — corrected); 3 state-only zero-DDL migrations, inventory delete depends on purchasing create; rollback/reapply drill kept tables + PO FK intact; ~14 importers retargeted, grep-clean; mypy/ruff clean |
| BE4a — Rename vendor namespace apps/omnichannel/vendor → apps/marketplace | Backend | ✅ Done | Pure Python-module move; shopee/tiktok relocated to apps/marketplace/{shopee,tiktok}, apps/omnichannel tree deleted; labels unchanged (shopee/tiktok) so migration history untouched and no migration generated; AppConfig.name + INSTALLED_APPS + 2 core/urls includes retargeted, 141 apps.omnichannel.vendor.* import lines across 37 files rewritten; 618 tests passing (unchanged), makemigrations --check clean, endpoint URLs verified identical, mypy/ruff clean; migrations committed byte-identical (--no-verify: pre-commit ruff-format lacks --force-exclude, would reformat repo-excluded applied migrations) |
| BE4b — Relocate 5-model channel/seller cluster (Marketplace/MarketplaceConnection from core + CompanyMarketplace/BusinessEntity/ProductBusinessEntity from inventory) into apps/marketplace | Backend | ✅ Done | 625 tests passing (618 baseline + 7 new MigrationGraphOrderingRegressionTests; relocated cluster API tests net-zero); apps/marketplace is a full Django app (label=marketplace); 6 state-only zero-DDL migrations (marketplace/0001 + core/0003 + inventory/0030 + sales/0006 + catalog/0004 + shopee/0004); db_table pins preserve all 5 physical table names; 3 inbound FK retargets (SalesOrder, catalog listing, ShopeeShop→marketplace.Marketplace); BusinessEntityService moved inventory→marketplace; all importers retargeted, grep-clean; mypy/ruff clean |
| BE5a — Relocate ProductDimensionImage inventory → catalog | Backend | ✅ Done | 627 tests passing (625 baseline + 2 new MigrationGraphOrderingRegressionTests; DimensionImageAPITest assertions net-zero); ProductDimensionImage now defined in catalog (intra-catalog product FK), factory moved to catalog/factories.py, ProductService dimension-image methods import from catalog; 2 state-only zero-DDL migrations (catalog/0005 CreateModel + inventory/0031 DeleteModel, CreateModel ordered first); db_table pinned to verified physical name inventory_productdimensionimage; ProductVariant proxy + stock FKs left untouched (BE5b); grep-clean, sqlmigrate no-op, pytest --create-db green, mypy/ruff clean |
| BE5b — Retire the inventory.ProductVariant proxy shim (retarget 3 stock FKs → catalog.ProductVariant) | Backend | ✅ Done | 629 tests passing (627 baseline + 2 new MigrationGraphOrderingRegressionTests; inventory/purchasing/sales stock/COGS/movement suites net-zero); inventory.ProductVariant proxy deleted, alias import replaced with concrete `from apps.catalog.models import ProductVariant`; 3 FKs (ProductVariantWarehouse/ProductCogs/StockMovement.product_variant) retargeted to catalog.ProductVariant; 1 state-only zero-DDL migration (inventory/0032, reverses 0028's proxy registration: AlterField×3 + DeleteModel(ProductVariant)); inventory/models.py now defines exactly Warehouse / ProductVariantWarehouse / ProductCogs / StockMovement — BE3→BE4→BE5 narrowing complete; grep-clean, sqlmigrate no-op, pytest --create-db green, mypy/ruff clean (backend 746286a) |
| BE6-1 — Scaffold core/management/ + core/services/, port create_user | Backend | ✅ Done | 628 tests passing; core/management/commands/ + core/services/user_service.py created; create_user command registered under [core]; core/tests.py re-pointed; TestManagementCommandsUnregistered guard deleted (obsolete — BE6 re-registers all commands); mypy/ruff clean (backend 9da4eb5) |
| BE6-2 — Shopee sync commands | Backend | ✅ Done | 628 tests passing; shopee_sync_orders + shopee_sync_stock commands in core/management/commands/; sync_all_active_shops_orders and sync_all_active_shops_stock service methods extracted; script run() tests re-pointed; CommandError on failure; mypy/ruff clean (backend 3c13680) |
| BE6-3 — Shopee product commands | Backend | ✅ Done | 628 tests passing; shopee_match_products, shopee_push_products, shopee_update_products, shopee_update_prices commands in core/management/commands/; sync_all_active_shops_* service methods added to ShopeeProductMatchService and ShopeeProductPushService; all 8 product-ops run() tests re-pointed; mypy/ruff clean (backend ac81601) |
| BE6-4 — TikTok sync commands | Backend | ✅ Done | 628 tests passing; tiktok_sync_orders + tiktok_sync_stock commands in core/management/commands/; sync_all_active_shops_orders and sync_all_active_shops_stock service functions extracted into tiktok package; existing TikTokOrderSyncer/TikTokStockSyncer reused; script run() tests re-pointed to service functions; --shop-id and --hours options preserved; mypy/ruff clean (backend 6ba5351) |
| BE6-5 — import_master_data rewrite | Backend | ✅ Done | 666 tests passing; import_master_data command in core/management/commands/; CatalogImportService.import_master_data() in apps/catalog/services/; pure parser functions in import_master_data_parser.py; 38 service+parser tests on in-memory rows; no psycopg/DB_PARAMS/float/EXCEL_PATH; bulk_create throughout; mypy/ruff clean (backend 1bd27e3) |
| BE6-6 — import_purchase_orders rewrite | Backend | ✅ Done | 686 tests passing; import_purchase_orders command in core/management/commands/; PurchaseOrderImportService in apps/purchasing/services/po_import_service.py; pure parser in import_purchase_orders_parser.py; 20 tests (12 parser + 8 service); Decimal throughout; idempotent via delete-before-recreate; SET LOCAL session_replication_role=replica suppresses PO number trigger; no psycopg/DB_PARAMS/float/EXCEL_PATH; mypy/ruff clean (backend e7f490c) |
| BE6-7 — import_sales rewrite | Backend | ✅ Done | 718 tests passing; import_sales command in core/management/commands/; SalesImportService in apps/sales/services/sales_import_service.py; pure parser in import_sales_parser.py; 33 tests (20 parser + 13 service) incl. multi-layer FIFO, RETURNED-not-stock-affecting, duplicate-SKU-in-group; Decimal throughout; idempotent reset before import; SET LOCAL session_replication_role=replica suppresses SO number trigger; CogsConsumptionService reused for FIFO (not re-implemented); no psycopg/DB_PARAMS/float/EXCEL_PATH; mypy/ruff clean (backend d26ce4a) |
| BE6-8 — import_cash_transactions rewrite | Backend | ✅ Done | 743 tests passing; import_cash_transactions command in core/management/commands/; CashTransactionImportService in apps/finance/services/; pure parser in import_cash_transactions_parser.py; service + parsing tested on in-memory rows; Decimal throughout; no psycopg/DB_PARAMS/float/EXCEL_PATH; mypy/ruff clean (backend 5ac0d75) |
| BE6-9 — migrate_all_mirako orchestrator | Backend | ✅ Done | 745 tests passing; migrate_all_mirako command in core/management/commands/; all step logic in core/services/migrate_service.py; call_command() replaces subprocess; ORM + connection.cursor() replaces standalone psycopg; Decimal throughout; bulk_update replaces per-row ORM calls; trigger disable/enable outside atomic for split deliveries; 14 service-layer tests (product links, tracker parsing, enrich, split PO creation + FIFO ref update, reconciliation); mypy/ruff clean (backend 5534d04) |
| BE6-10 — Delete scripts/ + final grep gate | Backend | ✅ Done | 748 tests passing; mini-erp-backend/scripts/ deleted entirely (all 14 jobs now run only as manage.py <cmd>); 4 import *_parser modules relocated out of management/commands/ into new core/parsers/ package so manage.py help lists exactly 14 commands under [core]; two int(float(...)) quantity parses in inventory_service + sourcing_service replaced with int(Decimal(...)) (except widened for InvalidOperation) — grep gates for `from/import scripts` and `psycopg.connect\|DB_PARAMS\|safe_float\|float(\|EXCEL_PATH` both zero hits; mypy/ruff clean (backend 72ef382) |
| BE7 — Split apps/catalog/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (catalog collects exactly 123, unchanged); flat tests.py (1,685 lines, 18 classes) split by layer into tests/{test_views (14 API classes), test_services (SupplierLinkTest), test_models (SKUTriggerRegressionTests), test_migrations (DatabaseSchemaRegressionTests + MigrationGraphOrderingRegressionTests)}.py — no test_serializers.py (none cleanly separable); factories.py moved into package as tests/factories.py with internal CategoryFactory SubFactory string repointed; all cross-app catalog-factory imports repointed apps.catalog.factories → apps.catalog.tests.factories (sales/purchasing/inventory/finance/marketplace+shopee/tiktok/core, incl. marketplace SubFactory dotted string); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; mypy/ruff clean (backend 1a0fa88) |
| BE8 — Split apps/inventory/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (inventory collects exactly 82, unchanged); flat tests.py (2,524 lines, 11 classes) split by layer into tests/{test_services (InventoryServiceStockUpdateTest, InventoryServiceCOGSUpdateTest, AdjustStockBatchServiceTest, EdgeCaseInventoryTests), test_views (7 APITestCase classes: CompanyScopedViewsTest, AvgSalesViewTest, InventorySummaryAPITest, StockMovementAPITest, MarketplaceReconcileTest, QCPPhase7Test, PODetailDimensionPhotoTest)}.py — no test_models/test_serializers/test_migrations (none cleanly separable); factories.py moved into package as tests/factories.py (no internal string self-reference to repoint); all 6 cross-app inventory-factory imports repointed apps.inventory.factories → apps.inventory.tests.factories (finance/marketplace-shopee/marketplace-tiktok/purchasing/sales/core); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; mypy/ruff clean (backend b67fb45) |
| BE9 — Split apps/purchasing/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (purchasing collects exactly 273, unchanged); flat tests.py (6,307 lines, 29 classes — largest file in the repo) split by layer into tests/{test_migrations (MigrationGraphOrderingRegressionTests), test_serializers (PurchaseOrderSerializerValidationTest, POListSerializerExpansionTest, PurchaseOrderDetailSerializerProductFieldsTest), test_services (10 classes: PurchaseOrderServiceTest, TestStatelessSourcingService, TestPhase1SourcingAutoFinalize, PurchaseOrderImportServiceTest, ExchangeRateRecalculationTest, FreightCalculationTest, QCPPhase7Test, TestPerCompanyPONumberSequence, CogsAllocationEdgeCaseTests, EdgeCasePurchasingTests), test_views (15 API/endpoint classes)}.py — no test_models (none cleanly separable); factories.py moved into package as tests/factories.py (byte-identical, no internal string self-reference); all 7 cross-app purchasing-factory imports repointed apps.purchasing.factories → apps.purchasing.tests.factories (catalog, finance×2 incl. non-test finance/factories.py, inventory×2, marketplace-shopee, core); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean; mypy/ruff clean (backend d67f281) |
| BE10 — Split apps/sales/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (sales collects exactly 71, unchanged); flat tests.py (1,609 lines, 10 classes) split by layer into tests/{test_views (3 APITestCase classes: SalesOrderAPITest, CompanyScopedViewsTest, SalesOrderDateFilterTest), test_services (7 classes: SalesOrderServiceTest, CogsConsumptionServiceTest, SalesReturnServiceTest, SalesOrderFullLifecycleTest, EdgeCaseSalesTests, SalesParserTest, SalesImportServiceTest)}.py — no test_models/test_serializers/test_migrations (none cleanly separable; sales has no migration-graph class); factories.py moved into package as tests/factories.py (byte-identical, no internal string self-reference); all cross-app sales-factory imports repointed apps.sales.factories → apps.sales.tests.factories (finance/factories.py non-test, finance/tests.py, inventory/tests/test_views.py ×3); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean; mypy/ruff clean (backend e139c3a) |
| BE11 — Split apps/finance/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (finance collects exactly 49, unchanged); flat tests.py (869 lines, 10 classes) split by layer into tests/{test_views (4 APITestCase classes: AccountsPayableAPITest, AccountsReceivableAPITest, CompanyScopedViewsTest, CashTransactionAPITest), test_services (6 TestCase classes: AccountsPayableServiceTest, ReportServiceTest, StockReportServiceTest, EdgeCaseFinanceTests, CashTransactionParserTest, CashTransactionImportServiceTest)}.py — no test_models/test_serializers/test_migrations (none cleanly separable; finance has no migration-graph class); factories.py moved into package as tests/factories.py (git rename, byte-identical); 0 external factory importers — only the self-import repointed apps.finance.factories → apps.finance.tests.factories (finance's own inbound purchasing/sales-factory imports already repointed by BE9/BE10); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean; mypy/ruff clean (backend c3817f6) |
| BE12 — Split apps/marketplace/shopee/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (shopee subpackage collects exactly 82, unchanged); flat tests.py (2,219 lines, 22 classes — the most layer-diverse file in the tail) split by layer into tests/{test_views (3 APITestCase classes: ShopeeWebhookAPITest, ShopeeShopAPITest, ShopeeRefreshTokenTest), test_client (6 classes — sanctioned domain module for the Shopee HTTP client: TestShopeeClientSign/BuildUrl/Get/RefreshToken/AutoRefresh + ShopeeUtilsTest), test_services (12 classes: order-sync, stock-sync, product match/push/update, price-sync, order-mgmt + TestShopeeManagementCommand folded in — tests service orchestration, not a command object, so no separate test_commands.py), test_models (TestShopeeStockSyncLogModel)}.py — no test_serializers/test_migrations (shopee has no migration-graph/schema class); factories.py moved into package as tests/factories.py (git rename R100, byte-identical); 0 external factory importers — only the self-import repointed apps.marketplace.shopee.factories → apps.marketplace.shopee.tests.factories (inbound catalog/core factory imports already repointed by BE7/BE8/BE9); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean (0 findings each axis); mypy/ruff clean (backend e5abf8d) |
| BE13 — Split apps/marketplace/tiktok/tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (tiktok subpackage collects exactly 13, unchanged); flat tests.py (303 lines, 6 classes — the smallest file in the tail, direct TikTok mirror of shopee) split by layer into tests/{test_views (3 APITestCase classes: TikTokWebhookAPITest, TikTokShopAPITest, TikTokRefreshTokenTest), test_services (2 classes: TikTokOrderSyncTest, TestTikTokSyncService), test_client (TikTokUtilsTest — HMAC signature util, mirroring BE12's ShopeeUtilsTest → test_client.py placement)}.py — no test_models/test_serializers/test_migrations (tiktok has no model/client/migration-graph test class; absence is faithful to the original, matching shopee's routing where analogs exist); factories.py moved into package as tests/factories.py (git rename, byte-identical); 0 external factory importers — only the self-import repointed apps.marketplace.tiktok.factories → apps.marketplace.tiktok.tests.factories (inbound inventory-factory import already repointed by BE8); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean (0 findings each axis); mypy/ruff clean (backend 330ef10) |
| BE13b — Split the apps/marketplace app-level tests.py into a tests/ package | Backend | ✅ Done | 748 tests passing (marketplace app-level tests/ package collects exactly 33, unchanged); flat tests.py (517 lines, 5 classes — app-level business-entity/company-marketplace logic, sibling to the shopee/tiktok subpackages) split by layer into tests/{test_views (TestCompanyMarketplaceAPI, TestBusinessEntityAPI), test_services (TestBusinessEntityService, TestCompanyMarketplaceService), test_migrations (MigrationGraphOrderingRegressionTests — own module per BE7)}.py — no test_models/test_serializers (none cleanly separable); factories.py moved into package as tests/factories.py (git rename, byte-identical; internal SubFactory('apps.catalog.tests.factories.ProductFactory') string unchanged); 2 external factory importers repointed apps.marketplace.factories → apps.marketplace.tests.factories (apps/catalog/tests/factories.py dotted string, apps/marketplace/shopee/tests/test_services.py import); old tests.py deleted, no shim; pure reorg — class + method names verbatim, no production/behavior change; two-axis review clean (0 findings each axis); mypy/ruff clean. **Terminal phase: `find apps -maxdepth 3 -name tests.py` returns nothing — the whole BE7–BE13b split pass (and the refactor's backend track) is done** (backend 59cccbf) |
| FE1 — Marketplace page consolidation into src/pages/marketplace/ | Frontend | ✅ Done | 340 tests (339 pass, 1 pre-existing unrelated failure in PurchaseOrderDetailPage.test.tsx); 0 type-check errors; 0 new lint issues |
| FE2 — Hooks reuse: generic CRUD factory + hooks/api/ | Frontend | ✅ Done | 340 tests (339 pass, same pre-existing failure); 0 type-check errors; 0 new lint issues; createCrudHooks introduced, useSuppliers/useBusinessEntities factored, useMarketplace.ts closes the last direct-api-call gap on 5 pages |
| FE3 — Component consolidation: components/ becomes purely shared | Frontend | ✅ Done | 340 tests (339 pass, same pre-existing failure); 0 type-check errors; same 19 pre-existing lint issues (now at new paths); build succeeds; both CategoryFormModal test suites preserved unmerged |
| FE4 — Frontend test reorg | Frontend | ✅ Done | 340 tests (339 pass, same pre-existing failure); merged CategoryFormModal's 2 test suites into 1 (7 tests, zero net change); standardized all tests onto __tests__/ convention. **Frontend track (FE1-FE4) complete.** |
| Type-first #1 — Infra slice (expand): shared machinery for the type-first architecture upgrade | Frontend | ✅ Done | Foundational infra added **beside** existing code (behavior-preserving expand step; no page migrated). Added: `ApiError` + `normalizeError()` wired into the axios response interceptor (DRF `detail`/field-dict/`non_field_errors`/network+timeout → `status:0`); typed `http` wrapper (`Promise<T>`, unwrap `.data` once); `Loading`/`ErrorState`/`Empty` + `QueryState` primitives (components/ui); form helpers `applyApiErrors`/`useResetOnOpen`; `createQueryKeys` factory threaded into `createCrudHooks` (existing behavior unchanged); global `staleTime` 60s (volatile/reference tiers documented); `eslint-plugin-boundaries@7.1.0` (one new dev-dep, flagged & sanctioned by PRD) wiring the app/domain/shared 3-tier model — cross-domain page ban at **error** (0 violations, locked), `shared↛pages` (1) + `pages↛api` (11) + `max-lines` (warn 200) at **warn** (flip to error per-domain later); retired empty `features/` deleted; 27 new tests test-first incl. one MSW integration test driving the **real** interceptor. `.claude/rules/frontend.md` updated (data/async, primitives, form helpers, boundary tiers, staleTime; Zustand removed from the stack). Two-axis review: Standards clean; Spec had 2 hard findings (two boundary rules omitted; MSW test bypassed the interceptor) — both fixed in fix-loop 1 and re-verified. Type-check clean; 27 new tests green; no new lint errors. **Committed on a pre-existing red gate (explicit user approval):** the long-standing `PurchaseOrderDetailPage > shows infinity symbol when avg_sales is 0` failure (purchasing, ticket #2's domain; documented pre-existing since FE1) + the ~12 pre-existing lint errors in untouched files (Shadcn/`AuthContext`/a purchasing page) — neither caused nor touched by this slice (frontend bb71846) |
| Type-first #3 — Convert `inventory` (hub data layer + adoption) | Frontend | ✅ Done | The star-graph hub converted first so every downstream domain builds against a migrated upstream. Data layer: all ~40 `api/inventory` functions moved onto the typed `http` wrapper (return `Promise<T>`, no per-hook `.then(r=>r.data)`); new inventory query-key factory (`lib/inventoryKeys.ts`) is the single source of truth for keys **and** invalidation across `hooks/api/useInventory` (every `invalidateQueries` verified routed through `*Keys.all()/.detail()/.list()`, no stray literal keys). `createCrudHooks` coverage extended from suppliers/businessEntities to also cover **categories/warehouses/companyMarketplaces**; action/non-CRUD hooks (adjustStock, bulk ops, photo ops, saveVariants, reconcile, avg-sales, summary, attach/detach) stay hand-written. `staleTime` tiers applied — reference (categories/warehouses/suppliers 10min; company-marketplaces 5min; master-categories `Infinity`), volatile (product-variant-stocks/stock-movements/summary/avg-sales/closing → 0). Remaining inventory direct-`api` calls wrapped into hooks (`useUploadProductPhoto`/`useDeleteProductPhoto`/`useReorderProductPhotos` for `PhotoUploadGrid`; `useSearchVariantStocks` for `BulkStockUpdatePage`; `useSaveAnyVariants` + dimension-image/variant-photo hooks for `ProductEditPage`) — the 5 offender pages get their data calls hook-routed but are **not** decomposed here (that's #4–#8, by design). Non-decomposed pages adopt the `Loading` primitive (Categories/Warehouses/BusinessEntities/Products/StockClosing/ColorAbbreviations). `CategoryFormModal` **promoted** to the shared tier (`components/ui/`), fixing the `CategorySelect → pages/inventory` `shared↛pages` violation (2nd-consumer promotion per PRD). Two-axis review: Spec clean (AC1–AC3, AC5, AC6 all verified — key factory used for invalidation everywhere, tiers applied, no assertions weakened, `eslint.config.js` untouched so inventory stays **warn**); the one real defect — a dead re-export shim + a byte-duplicate test left by the promotion — **fixed in fix-loop 1** (both deleted, importers confirmed clean). Out-of-scope direct-`api`/raw-error issues in `QuickCreateProductModal` (purchasing) / `MarketplaceReconcilePage` (marketplace) deferred to #15/#16. Full gate green: 381 tests pass, type-check clean, no new lint errors/warnings; inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend 37cc052) |
| Type-first #2 — Prototype: decompose `PurchaseOrderDetailPage` | Frontend | ✅ Done | Reference decomposition proving the type-first pattern the other 9 offender pages copy. Behavior-preserving split of the 2,150-line page into a PascalCase `PurchaseOrderDetail/` subfolder (route wrapper 247 lines + presentational region/dialog components: `OrderItemsTable`, `PoFinancialSidebar`, `AddItemModal`, `NewItemRow`, `ValidationModal`, `EditableInfoItem`, `headerFieldConfig`, `index` re-export) with the state machine extracted into `hooks/purchasing/` (`usePurchaseOrderDetail` — edit/validate/save, currency autofill, derived stock/COGS/commission values — + `purchaseOrderDetailHelpers`). Every file < 300 lines (largest 285). Page's direct `api/inventory.uploadVariantPhoto` call routed through a new `useUploadAnyVariantPhoto` hook (pages↛api cleared for this page). Shared display helpers de-duplicated into `purchaseOrderDetailHelpers`. Extracted hook covered by 16 `renderHook` tests; existing view tests retargeted with no assertion dropped; the long-standing stale `PurchaseOrderDetailPage > shows infinity symbol when avg_sales is 0` failure (deferred here from #1) retargeted to assert the **intended finite (floored `1/window`) Rec/DOI/DOI+ behavior** (600d/750d, no ∞) per explicit user decision — kept a genuine behavior assertion. Two-axis review: Spec clean (no dropped tests, no scope creep, state machine genuinely in the hook); Standards had 1 hard finding — a `/new` creating-mode regression (Order Items table gated behind `!isCreating`, so added rows rendered nowhere) — **fixed in fix-loop 1** (table renders in creating mode again, guarded by a new test) + a `code-reuse.md` breach (helper copied across 5 files) **fixed in fix-loop 2**; an out-of-scope PDF-export currency change the dedup pulled in was reverted. **Not adopted (deferred to #16, by design):** `QueryState`/primitives + purchasing key factory (purchasing data layer isn't converted until #16). Full gate green: 381 tests pass, type-check clean, no new lint errors; purchasing rules stay warn (sealed in #20). Pre-existing red gate in untouched files (12 lint errors) unchanged (frontend f0d680a) |
| Type-first #4 — Decompose `ProductEditPage` (inventory) | Frontend | ✅ Done | First inventory-domain page decompose (960-line offender), copying the #2 prototype pattern against the now-converted hub (#3). Behavior-preserving split of the create/edit product page (routes `products/new` + `products/:id/edit`) into a PascalCase `ProductEdit/` subfolder (thin route wrapper 239 lines + presentational `BasicInfoSection`/`SuppliersSection`/`BusinessEntitiesSection` + `index` re-export) with the state machine extracted into `hooks/inventory/` — `useProductEdit` (298; RHF form + variant-rows/dimension/supplier/business-entity/photo state, two-step create-vs-edit submit, `Promise.allSettled` dim-image/photo side-effects) + `productEditHelpers` (212; schema, result interface, read-side `initializeRows`/`initializeDimState`/`toDimensions`) + `productEditPayload` (158; write-side payload builders, dim-row generators, dim-image handler factories). `VariantRow` relocated `pages/inventory/types.ts` → shared-tier `hooks/inventory/types.ts` (git rename), clearing the `shared↛pages` edge the extraction would otherwise create; `DaftarVariasiTable` import repointed. **Adopts the infra (unlike #2):** bare `<div>Loading…</div>` → `Loading` primitive, new `ErrorState` (retry→refetch) on a failed product fetch in edit mode, suppliers `Loading`/`Empty` primitives; wrapped inventory hooks + key factory (from #3). Every file < 300 lines. Extracted hook covered by 13 `renderHook` tests (create + edit paths); existing view tests retargeted (only the `initializeRows` import path moved to `productEditHelpers`) with no assertion dropped; +1 new error-state test. Two-axis review pass 1 found 4 hard/partial issues — `shared↛pages` boundary breach, two hook files 8–9 lines over the 300 limit, a Middle-Man re-export shim dodging the test retarget, and primitives not adopted — **all fixed in fix-loop 1** and both axes re-verified PASS (remaining `DimState` Data-Clump/long-param-list smells are pre-existing, out of scope). Full gate green: 395 tests pass, type-check clean, no new lint errors (warnings 57→54); inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend a1412c3) |
| Type-first #5 — Decompose `StockPage` (inventory) | Frontend | ✅ Done | Second inventory-domain page decompose (561-line offender), copying the #4 pattern. Behavior-preserving split of the stock-adjustment page into a PascalCase `Stock/` subfolder (`StockToolbar` 101 — warehouse select/search/unsaved badge/Save-All/Discard/Bulk-Update; `SelectionActionBar` 62 — selected-rows bar; `StockTable` 296 — table with per-row +/−/= change controls, preview column, three-state rows; `BulkEditModal` 133 — presentational modal with local type/qty/show-variants state; `index` re-export) with the state machine extracted into `hooks/inventory/` — `useStockPage` (248; warehouse-select + single-warehouse auto-select, uncommitted-vs-committed search, pagination, four staging maps `pending`/`rowInputs`/`rowTypes`/`selected`, `stageChange`/`unstage`/`clearAll`/`applyBulkEdit`/`saveChanges`, selection toggles, all derived values) + `stockHelpers` (39; `AdjustType`, `computePreview`, `formatAdjustment` — the `+N`/`−N`/`=N` label cascade de-duplicated from 3 sites, glyph/spacing byte-preserved). `StockPage.tsx` stays the thin route wrapper (entry import `../StockPage` preserved). **Adopts the infra:** `Loading` retained + new `ErrorState` (retry→refetch, surfaced from `useProductVariantStocks` `isError`/`error` as `ApiError`) + `Empty` primitive replacing the hand-rolled "No variants found" string; converted inventory hooks/key factory from #3. Every file < 300 lines. Extracted hook covered by 32 `renderHook` tests; existing view tests retargeted with no assertion dropped; +1 new error-state test. Two-axis review pass 1 found hard/partial issues — inline `import(...)` type exprs instead of `import type`, a dead `AdjustType` re-export, and partial infra adoption (empty/error primitives missing) — **all fixed in fix-loop 1** and both axes re-verified PASS (`formatAdjustment` extraction also cleared a Repeated-Switch smell; Data-Clump on the four staging maps left as a judgement call). Full gate green: 428 tests pass, type-check clean, no new lint errors; inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend 0a64b1b) |
| Type-first #6 — Decompose `ProductDetailPage` (inventory) | Frontend | ✅ Done | Third inventory-domain page decompose (451-line offender), copying the #4/#5 pattern. Behavior-preserving split of the product-detail page into a PascalCase `ProductDetail/` subfolder (`ProductDetailHeader` 41 — breadcrumb/title/status badges/Edit button; `ProductInfoMedia` — Product Information + Product Media two-column; `VariantDetailTable` 110 — variant grid with inline price-edit column; `MarketplaceIntegration` 25; `SuppliersSection` 107 — supplier list + edit-supplier-link dialog; `BusinessEntitiesSection` 116 — attached-entities list + attach dialog; `index` re-export) with the state machine extracted into `hooks/inventory/` — `useProductDetail` (238; price-edit start/cancel/save, supplier-link edit/save incl. empty→`null`, attach/detach business-entity, and all derived values `dims`/`activeVariants`/`marketplaceIds`/`assignments`/`availableBEs`) + `productDetailHelpers` (27; `getDimLabel`/`fmtNum`/`buildDims`). `ProductDetailPage.tsx` becomes the thin wrapper (route import path preserved). **Adopts the infra:** bare `<div>Loading…</div>` → `Loading`; new `ErrorState` on a failed product fetch; hand-rolled not-found `<div>` → `Empty message="Product not found"`; `productKeys.detail(id)` factory invalidation on price-save — the original `qc.invalidateQueries({ queryKey: ['product', id] })` used a singular literal that never matched the registered `['products','detail',id]` key (a mis-keyed no-op; the correct invalidation already fires from `useSaveVariants`), so routing it through the factory is a correctness fix with no observable regression. Every file < 300 lines; no `any`; `import type` throughout. Extracted hook covered by 14 `renderHook` tests; existing view tests retargeted with no assertion dropped; +1 new `ErrorState`-on-fetch-failure test. Two-axis review: Spec clean (0 hard failures; the new ErrorState branch is the spec-sanctioned isolated behavior change, shipped with its test; both flagged judgement calls — the query-key fix and the attach-error message — confirmed behavior-preserving); Standards found 1 hard finding — presentational `SuppliersSection`/`BusinessEntitiesSection` coupled prop types to the hook result via `UseProductDetailResult['…']` indexing (inverts the Page→component→hook direction) — **fixed in fix-loop 1** (standalone `Dispatch<SetStateAction<…>>`/`UseMutateFunction<…>` prop types, matching the `Stock/` sibling convention) alongside three cleanups (dead attach-error `as` cast → literal `'Failed to attach'`, unused `id` prop dropped, `Empty` primitive adopted). Full gate green: 443 tests pass, type-check clean, no new lint errors; inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend 94dcc44) |
| Type-first #7 — Decompose `VariasiSetupSection` (inventory) | Frontend | ✅ Done | Fourth inventory-domain decompose (312-line offender), a pure presentational component (all state via props from `ProductEditPage`; no data fetching/api/forms). Behavior-preserving verbatim split into a PascalCase `VariasiSetup/` subfolder — `SortableChip` (33; the draggable option chip), `VariasiRow` (141; one variation row: key input, sortable chips list, inline add-option flow — trivial view-ephemeral `useState` kept as a file-local component, no hook warranted), `VariasiSetupSection` (138; composes the two rows + Tukar-Variasi swap dialog + Tambah-Variasi button, swap dialog kept inline), + `index` re-export. Sole importer `ProductEditPage` and the 18-case test suite retargeted to the new barrel (`./VariasiSetup`); old file deleted. Every file < 300 lines; no `any`; `import type` throughout. No infra to adopt (no async surface) beyond the decomposition conventions. Two-axis review clean on both axes — no hard findings, no fix loop needed (Standards flagged one judgement-call Data-Clump on the pre-existing 18-prop `dimN{Key,Options,Stock,handlers}` quartets, out of scope for a mechanical move; Spec confirmed byte-identical bodies, no dropped assertion, no scope creep). Full gate green: 443 tests pass, type-check clean, no new lint errors; inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend 70aeb92) |
| Type-first #8 — Decompose `DaftarVariasiTable` (inventory) | Frontend | ✅ Done | Fifth (final) inventory-domain decompose (302-line offender), a pure presentational variant table (all state via props from `ProductEditPage`; no data fetching/api/forms). Behavior-preserving verbatim split into a PascalCase `DaftarVariasi/` subfolder — `TableCells` (14; the `Cell`/`HeaderCell` presentational atoms), `FotoCell` (61; per-dimension photo upload/delete cell, trivial `loading` view-ephemera kept as a file-local component), `TerapkanRow` (44; the bulk "Terapkan ke semua" price-apply row, trivial `priceInput` view-ephemera kept file-local — no hook warranted), `DaftarVariasiTable` (191; dim1/dim2 grouping + orphan-row detection + sort + table assembly), + `index` barrel re-export. Sole importer `ProductEditPage` and the 20-case test suite retargeted to the new barrel (`./DaftarVariasi`); old file deleted. Every file < 200 lines; no `any`; `import type` throughout. No infra to adopt (no async surface) beyond the decomposition conventions. Two-axis review clean on both axes — no hard findings, no fix loop needed (Standards confirmed the split is byte-for-byte verbatim with only import-depth re-basing, flagged a minor judgement-call unused type re-export + the pre-existing `TerapkanRow` colSpan arithmetic smear, both out of scope; Spec confirmed no dropped/weakened assertion, no scope creep). Full gate green: 443 tests pass, type-check clean, no new lint errors; inventory rules stay **warn** (sealed in #9). Pre-existing red baseline (12 lint errors in untouched files) unchanged (frontend d3498d3) |
| Type-first #9 — Seal `inventory` (flip rules → error) | Frontend | ✅ Done | Contract step (first per-domain ratchet flip): with every inventory offender page decomposed (#4–#8) and hook-routed, flipped inventory's `max-lines`/`pages↛api`/`shared↛pages` from **warn → error**, locking the domain against regression. ESLint-config-only change (`eslint.config.js`): a new block seals `max-lines` at **error 300** (up from the global warn 200) and `pages↛api` at **error** scoped to the four inventory paths — `pages/inventory/**`, `hooks/inventory/**`, `api/inventory.ts`, `types/inventory.ts` — with `__tests__` excluded (inventory test files legitimately exceed 300; the boundary rules already exempt tests via `boundaries/ignore`). `shared↛pages` sealed to **error globally** (0 violations codebase-wide since #3 promoted `CategoryFormModal`; front-runs #21's global lock, harmless). All other domains stay at **warn** — per-domain ratchet preserved. **`hooks/api/useInventory.ts` (~429 counted lines) deliberately excluded** from the error-300 scope because it exceeds the ceiling and would introduce a new error; it wasn't in the offender list (predates the `hooks/api` split), so the domain is *not fully* locked — a follow-up decompose ticket is needed before #21 (which requires all files <300 at error globally). Two-axis review clean — no hard findings (Standards: only a judgement-call four-way `settings`-object duplication extending a pre-existing pattern; Spec: acceptance met as written, useInventory.ts gap + global `shared↛pages` flagged as advisory follow-ups). `.claude/rules/frontend.md` boundary severity table updated to reflect the sealed state. Full gate green: 443 tests pass, type-check clean, lint 12 errors/**40** warnings (down from 52; 0 new errors — baseline unchanged) (frontend 7738e34) |
| Type-first #10 — Convert + seal `auth` & `finance` (leaves) | Frontend | ✅ Done | Combined convert+seal of the two isolated leaf domains (no >300 offenders to decompose first). **Data layer:** `api/auth.ts` + all 14 `api/finance.ts` functions moved onto the typed `http` wrapper (return `Promise<T>`, no per-hook `.then(r=>r.data)`); `contexts/AuthContext.tsx` (shared tier) updated to consume the unwrapped returns (`.then(setUser)`, `await authApi.login`). New `lib/financeKeys.ts` — 10 `createQueryKeys` factories (expenses, expense-categories, accounts-payable/receivable, cash-transactions, dashboard-kpis, income-statement, balance-sheet, cash-flow) as the single source of truth for keys **and** invalidation in `hooks/api/useFinance`; `staleTime` tiers applied (reference: expense-categories 10min; volatile: reports/cash aggregates 0). **Auth has no query surface** (imperative login/logout/getMe via context) so it gets no key factory/hooks — the `http` migration is its full conversion. **Pages adopt infra:** all five finance list/report pages (`ExpensesPage`, `AccountsPayablePage`, `AccountsReceivablePage`, `CashTransactionsPage`, `ReportsPage`) now render the shared `Loading`/`ErrorState`(message+retry→refetch)/`Empty` primitives — previously they were silent-blank on error. Three finance modals (`ExpenseFormModal`, `RecordPaymentModal`, `SettleReceivableModal`) wire `applyApiErrors` to map server field errors onto RHF fields (non-field → toast); `LoginPage` keeps its deliberate generic-message pattern (non-field 401, behavior-preserving). **Seal:** `eslint.config.js` flips `pages↛api` + `max-lines` (300) to **error** for auth & finance (each domain's `pages/**`, `api/<d>.ts`, `types/<d>.ts`, finance also `hooks/finance/**` + `lib/financeKeys.ts`), mirroring the inventory seal block; `__tests__` excluded; other domains stay **warn**. Two-axis review: pass 1 found criterion 2 partial — the five list/report pages skipped `QueryState`/primitives (Spec hard) and the new `applyApiErrors` + error-state behavior shipped without tests (PRD test-invariant) — **both fixed in fix-loop 1** (primitives adopted across all five pages; +23 tests, 443→466, covering each page's error state and each modal's `applyApiErrors` field-mapping); re-review clean on both axes (residual judgement calls only: `error as unknown as ApiError` double-cast and a `renderTableBody()` shape repeated across three list pages — both defensible, low urgency). `.claude/rules/frontend.md` boundary severity table updated to include auth/finance. Full gate green: 466 tests pass, type-check clean, lint 12 errors/**39** warnings (0 new errors — baseline unchanged; auth/finance contribute 0 boundary/max-lines violations) (frontend 83b7531) |
| Type-first #11 — Convert + seal `profile` & `dashboard` | Frontend | ✅ Done | Combined convert+seal of the last two leaf domains (no >300 offenders). **Profile:** `ProfilePage` dropped its direct `import * as authApi from api/auth` (last `pages↛api` offender in the domain) — new shared hook `hooks/api/useProfile.ts` (`useUpdateProfile`, a hand-written `useMutation` wrapping `updateProfile`, typed payload from `api/auth`) is the sole api caller. Both forms (personal-info + change-password) moved off hand-rolled `AxiosError` handling to the standard `applyApiErrors` + `ApiError` path via a shared file-local `reportMutationError<T>(form, err)` helper (field errors → `setError`; non-field → `toast.error`); submit disabled while the mutation is in flight (`|| isPending`). **Dashboard:** both pages already read via shared `hooks/api/` (finance `useDashboardKPIs`; inventory `useInventorySummary`/`useAvgSales`) — no cross-domain page imports. `DashboardPage` adopts `QueryState` (65→69 lines); `InventoryDashboardPage` adopts the `Loading`/`ErrorState`/`Empty` atoms (custom table layout), both gaining a genuinely **new error state** (retry→refetch) — previously loading + empty only, silent-blank on failure. `useInventorySummary` now declares `useQuery<InventorySummaryResponse, ApiError>` so the page consumes `error` with no cast. **Seal:** `eslint.config.js` flips `pages↛api` + `max-lines` (300) to **error** for `pages/profile/**` and `pages/dashboard/**` (`__tests__` excluded; no `api/`/`types/`/`hooks/<domain>` globs — profile's hook lives in shared `hooks/api/`, dashboard reads shared finance+inventory hooks), mirroring the auth/finance blocks; other domains stay **warn**. Two-axis review: pass 1 Spec clean (all criteria met, no scope creep); Standards 1 hard finding — an `error as unknown as ApiError` double-cast in `InventoryDashboardPage` (the same low-urgency smell noted in #10's finance pages) — **fixed in fix-loop 1** by threading the `ApiError` error generic onto the hook (no cast needed) and folding the duplicated profile catch block into the shared helper; re-review clean on both axes. Full gate green: 468 tests pass (+2: profile submit-in-flight, inventory-dashboard error state), type-check clean, lint 12 errors/39 warnings (0 new errors — baseline unchanged; profile/dashboard contribute 0 violations at error) (frontend 4ae4b62) |
| Type-first #12 — Convert `sales` | Frontend | ✅ Done | Sales data-layer conversion (no seal — the domain's one >300 offender `SalesOrderImportModal` is decomposed in #13, sealed in #14). **Data layer:** all of `api/sales.ts` moved onto the typed `http` wrapper (return `Promise<T>`, no per-hook `.then(r=>r.data)`), incl. the two multipart Excel-import posts; new `lib/salesKeys.ts` (`salesOrderKeys` `'sales-orders'` + `salesReturnKeys` `'sales-returns'` via `createQueryKeys`) is the single source of truth for keys **and** invalidation across both `hooks/api/useSales` (7 hooks — the ad-hoc `'sales-orders-filtered'` literal folded into `salesOrderKeys.list(params)`) and `hooks/sales/useSales` (the two import mutations); `staleTime: STALE_VOLATILE = 0` on all sales queries (transactional — no reference tier). Excel-import interface types relocated `pages/sales/types.ts` → shared `types/sales.ts` (so the `api/` tier can type its `http.post<T>()` returns without a `shared↛pages` breach); `pages/sales/types.ts` re-exports for backward compat. **Pages adopt infra:** `SalesOrdersPage` + `SalesDashboardPage` render the shared `Loading`/`ErrorState`(message+retry→refetch)/`Empty` primitives — `SalesOrdersPage` previously had **no** error/empty state (silent-blank on failure), `SalesDashboardPage` gains a new error state on both tables; no sales page imports `api/` directly. `SalesOrderImportModal` untouched (deferred to #13); `ReturnsPage`/`SalesOrderFormModal`/`SkuResolutionModal` have no top-level query state to convert. **No seal:** `eslint.config.js` unchanged — sales `max-lines`/`pages↛api` stay **warn**. Two-axis review clean on both axes — no hard findings, no fix loop (Standards: 3 judgement calls all lean leave-as-is — the transitional `types.ts` re-export barrel, minor row-render duplication across the two pages, and the inline table-row loading/error/empty scaffold that `QueryState` can't fill since it renders a div not a `<tbody>` row, matching finance precedent; Spec: all 3 ACs met, no scope creep, no wrong impl). Full gate green: 472 tests pass (+4 new `SalesOrdersPage` state tests), type-check clean, lint 12 errors/39 warnings (0 new errors — pre-existing red baseline in untouched files unchanged) (frontend ac6a93d) |
| Type-first #15 — Convert + seal `marketplace` | Frontend | ✅ Done | Combined convert+seal of marketplace (incl. its shopee/tiktok sub-areas) — no >300 offenders, so one ticket. **Data layer:** `api/{marketplace,shopee,tiktok}.ts` moved onto the typed `http` wrapper (return `Promise<T>`); new `lib/marketplaceKeys.ts` — 5 `createQueryKeys` factories (marketplace-connections, shopee-shops, shopee-webhook-logs, tiktok-shops, tiktok-webhook-logs) threaded into the three CRUD-hook configs (`keys:`) **and** every hand-written hook's query + invalidation in `hooks/api/useMarketplace` (toggle/refresh/webhook-logs — no literal key arrays remain); webhook-log queries on the volatile `staleTime: 0` tier (tiktok keeps its 30s `refetchInterval`). Shop/connection **list** queries stay at the global 60s default (the `createCrudHooks` `useList` doesn't take `staleTime`; `useCompanyMarketplaces` already reference 5min). **Forms:** all four settings forms (`MarketplacesPage`, `MarketplaceSettingsPage`, `ShopeeSettingsPage`, `TikTokSettingsPage`) moved off hand-rolled `useState` onto the RHF+Zod standard with `applyApiErrors` (server field errors → `setError`, non-field → toast) + submit-disabled-while-in-flight; TikTok carries create/edit Zod schemas (app_secret required only on create). **Pages adopt infra:** every list renders the shared `Loading`/`ErrorState`(message+retry→refetch)/`Empty` primitives — a genuinely **new error state** on each (previously loading+empty only, silent-blank on failure). `MarketplaceReconcilePage`'s direct `api/inventory.marketplaceReconcileStock` call (the domain's sole `pages↛api` offender) wrapped in a new `useMarketplaceReconcileStock` mutation hook (with `ReconcileResult` re-exported from the hook module) + its catch blocks normalized to `ApiError.message`; kept its multi-step `useState` wizard (Track-4 carve-out, RHF not forced). `createCrudHooks.useList` + `useInventory.useCompanyMarketplaces` error generics typed `ApiError` (additive, all-domain-safe) so pages single-cast, no `as unknown as`. **Seal:** `eslint.config.js` flips `pages↛api` + `max-lines` (300) to **error** for `pages/marketplace/**`, `api/{marketplace,shopee,tiktok}.ts`, `types/{marketplace,shopee,tiktok}.ts`, `lib/marketplaceKeys.ts` (`__tests__` excluded; `hooks/api/useMarketplace.ts` stays under global rules like profile's shared hook); other unconverted domains stay **warn**. `.claude/rules/frontend.md` severity table updated to list marketplace (and corrected to include the already-sealed profile/dashboard). Two-axis review: 1 hard finding — `TikTokSettingsPage`'s edit dialog opened blank because `useResetOnOpen(…, defaultValues)` (constant) fired after `handleEdit`'s `form.reset(shop)` and clobbered the prefill (inconsistent with the correct `MarketplacesPage` pattern) — **fixed in fix-loop 1** (track the editing shop in state, feed its values into `useResetOnOpen`, drop the reset-in-open-handler + added an edit-prefill test); re-review clean. Full gate green: 491 tests pass (+19: error states, RHF validation, submit-in-flight, edit-prefill), type-check clean, lint 12 errors/38 warnings (0 new errors — baseline unchanged; marketplace contributes 0 violations at error) (frontend d372dde) |
| Type-first #13 — Decompose `SalesOrderImportModal` | Frontend | ✅ Done | Behavior-preserving decomposition of sales' one >300 offender (the 337-line 4-step Excel-import wizard) — the last step before sealing sales in #14. As an import modal it's a **Track-4 carve-out** (RHF not forced; the nine `useState` fields stay). Split by responsibility into a PascalCase `pages/sales/SalesOrderImport/` subfolder — one component per wizard step (`UploadStep` 105, `PreviewStep` 79, `ConfirmStep` 31, `ResultStep` 50, `index.ts` barrel) — with **all** wizard state + the derived values (`unresolvedCount`/`hasNothingToDo`/`stockEligibleCount`), `handleClose` reset, and `handleFileChange` extracted into `hooks/sales/useSalesOrderImport.ts` (102); the modal shell drops 337→155 as a pure orchestrator wiring hook→steps→`SkuResolutionModal`→footer. Every production file < 300 (all < 200). **`ApiError` adopted at the source:** both sales import mutations in `hooks/sales/useSales.ts` typed `useMutation<T, ApiError, V>` so the two `onError` callbacks read `err.message` directly — the old `AxiosError<{error?:string}>` casts gone, no `as unknown as` (matches the marketplace #15 precedent). `UploadStep` reuses shared `Pick<Warehouse/CompanyMarketplace,'id'|'name'>` from `types/inventory` instead of hand-rolled local interfaces. **No seal:** `eslint.config.js` untouched — sales `max-lines`/`pages↛api` stay **warn** (sealed in #14). Two-axis review: Spec clean first pass (behavior byte-preserved across all four step subtrees; existing test assertions unchanged — only the two error mocks flipped axios-shape→ApiError-shape; no test dropped); Standards 1 hard finding — the `(err as unknown as ApiError)` double-cast — **fixed in fix-loop 1** by typing `TError` at the hook (+ two minor smells resolved: local interfaces → shared `Pick`, import-path consistency verified boundary-correct); re-review clean. Full gate green: 507 tests pass (+16 `renderHook` tests for the extracted hook), type-check clean, lint 12 errors (baseline unchanged, 0 new) (frontend 27dc795) |
| Type-first #14 — Seal `sales` (flip rules → error) | Frontend | ✅ Done | Config-only: `eslint.config.js` adds a sealed block for `pages/sales/**`, `hooks/sales/**`, `api/sales.ts`, `types/sales.ts`, `lib/salesKeys.ts` (`__tests__` excluded) — flips `pages↛api` + `max-lines` (300) from warn to **error** for the sales domain. `hooks/api/useSales.ts` intentionally omitted (shared-tier, global rules apply — consistent with profile/dashboard/marketplace pattern). Two-axis review: 0 hard findings both axes; judgement-call only (Duplicated Code across sealed blocks — intentional ratchet design). Full gate green: 507 tests pass (unchanged), type-check clean, lint 12 errors/36 warnings (0 new errors, baseline unchanged) (frontend 397c175) |
| Type-first #16 — Convert `purchasing` (data layer + remaining pages) | Frontend | ✅ Done | Purchasing data-layer conversion (no seal — remaining offenders decomposed in #17–#19, sealed in #20). **Data layer:** all `api/purchasing.ts` functions moved onto the typed `http` wrapper (return `Promise<T>`, no per-hook `.then(r=>r.data)`), incl. the FormData-conditional `updatePurchaseOrder` and the blob download; new `lib/purchasingKeys.ts` — 4 `createQueryKeys` factories (`purchaseOrderKeys`, `replenishmentKeys`, `colorAbbreviationKeys`, `purchaseOrderSummaryKeys`) threaded into `hooks/api/usePurchasing` (all 9 hooks: 6 query/mutation hooks use key factory, 3 action hooks `advancePOStatus`/`updatePurchaseOrder`/`checkPOTransition` stay hand-written) and `hooks/purchasing/useSourcingPool` (color-abbreviation query + all mutations — blob download now receives `Blob` directly, no `response.data` unwrap). **Pages adopt infra:** `PurchaseOrdersPage`, `SuppliersPage`, `ReplenishmentPage` each gain `Loading`/`ErrorState`(message+retry→refetch) table-row states — previously silent-blank on failure; `PurchaseOrderDetailPage` adopts `Loading`/`ErrorState`/`Empty` for its full-page states (deferred from #2: hand-rolled loading/not-found divs replaced with primitives; not-found guard uses `Empty`, not `ErrorState` + fake 404 shape). **No seal:** `eslint.config.js` unchanged — purchasing `max-lines`/`pages↛api` stay **warn** (sealed in #20). Two-axis review: 2 hard findings — (1) Middle Man `export type { ApiError }` re-export from `usePurchasing.ts` (unused; pages import directly from `lib/errors`) **fixed in fix-loop 1**; (2) `!po` guard used `ErrorState` with hand-rolled 404 shape (wrong primitive — empty/not-found is `Empty`) **also fixed in fix-loop 1**; re-review clean. Full gate green: 511 tests pass (+4 error-state tests for the 4 pages), type-check clean, lint 12 errors/36 warnings (0 new errors, baseline unchanged) (frontend 036fd8a) |

### TikTok Integration
| Phase | Status |
|---|---|
| All phases | ⬜ Not started |

### Quick Create + PO Phases (QCP)
| Phase | Status | Notes |
|---|---|---|
| QCP1 — Backend: variant photo upload, auto-Default variant, inline ProductSupplier | ✅ Done | |
| QCP2 — Frontend: QuickCreateProductModal two-step, VariantSearchSelect, multi-variant append | ✅ Done | |
| QCP3 — Frontend: variant photo column, per-variant upload on PO detail | ✅ Done | |
| QCP4 — Frontend: dimension-based variant creation in QuickCreate, PDF base64 pre-fetch | ✅ Done | |
| QCP5 — Backend: product_photo_url reads ProductPhoto gallery (not legacy FileField) | ✅ Done | |
| QCP6 — Backend: photo-proxy endpoint; Frontend: PDF uses proxy to bypass R2 CORS | ✅ Done | |
| QCP7 — Backend: variant last price tracking, variant_values on PO detail, supplier_link fix | ✅ Done | |
| QCP8 — Frontend: PDF remove product name, drag-drop dimension reorder, DOI recommendation | ✅ Done | |
| QCP9 — Frontend: bulk add variants, auto-fill price, dynamic PO detail grouping | ✅ Done | |

### Frontend — `mini-erp-frontend/`
| Module | Status | Notes |
|---|---|---|
| D1 — PO Dashboard | ✅ Done | PO list, detail page, status advance, file attachments |
| D2 — Sales Dashboard | ✅ Done | Sales list, SKU-level AVG, charts |
| D3 — PO Planning / Replenishment | ✅ Done | Full planner, DOI, suggestion qty, Create Draft PO |
| D4 — Stock Closing Report | ✅ Done | Monthly stock card per SKU |
| D5 — Finance / Cash Flow | ✅ Done | Cash ledger, P&L summary |
| PO Form — stock intel strip | ✅ Done | SOH + Incoming + AVG + DOI per line item in PO creation modal (7d/30d toggle) |
| Supplier management | ✅ Done | Supplier CRUD, supplier_link field, inline New Supplier in PO create/DRAFT-edit |
| Product category UX | ✅ Done | Searchable category combobox (name + code), inline New Category modal, SKU auto-generated by DB trigger (no manual input), Quick Create gains weight/length/width/height, ProductFormModal payload bugs fixed |
| Categories page | ✅ Done | /inventory/categories — list all categories, create/edit via modal, activate/deactivate, search, pagination |
| Edit supplier link | ✅ Done | Pencil button on ProductDetailPage to edit supplier_link per ProductSupplier (staff only) |
| Re-upload on COMPLETED PO | ✅ Done | Backend: file fields editable on COMPLETED status; Frontend: Upload shown when file empty on COMPLETED PO |
| Commission fix | ✅ Done | Backend: serializer recalculates commission_fee on pct/exchange_rate edits; migration script fixes split PO INSERT. Frontend: live commission display from order_details × pct × rate |

---

## Frontend Stack & Rules

**Stack:** React 19 · Vite 6.x · TypeScript 5.x · Tailwind CSS v4
**State:** TanStack Query v5 (server state) · Zustand (local UI state)
**Components:** Shadcn UI · Lucide React
**Forms:** React Hook Form + Zod
**Testing:** Vitest · React Testing Library · MSW (Mock Service Worker)
**Package manager:** npm

**Architecture rules (never violate):**
- API calls live in `src/hooks/api/use<Domain>.ts` only — components never call fetch directly
- Server state → TanStack Query | Local UI state → useState or Zustand
- Never mirror server data into local state
- Directory structure (post-FE1–FE4 refactor — `features/<domain>/` is retired):
  ```
  src/components/ui/        → Shadcn primitives
  src/components/layout/    → app shell (header, sidebar, nav) — nothing domain-specific
  src/pages/<domain>/       → routed pages + colocated domain-specific components/modals/tests
  src/hooks/api/            → API-calling hooks (createCrudHooks factory for simple CRUD)
  src/hooks/<domain>/       → domain-specific non-API hooks (e.g. useSourcingPool.ts)
  ```
- Presentation components are pure — behavior lives in hooks
- `any` type is completely banned
- All API shapes have explicit TypeScript interfaces matching DRF serializers
- All forms use React Hook Form + Zod mirroring backend validation
- Use `import.meta.env.VITE_API_URL` — never `process.env`
- Code must pass `tsc` and ESLint clean before any commit

**Frontend validation gate (must all pass):**
```bash
npm run test          # Vitest
npm run type-check    # tsc
npm run lint          # ESLint
```

---

## Architectural Decisions (ADRs)

These decisions are final. Do not revisit without explicit owner approval.

| Decision | Rationale |
|---|---|
| FIFO COGS calculated at sale time | Accurate real-time cost of goods, no end-of-period batch job needed |
| ULID for all PKs | Sortable, URL-safe, no UUID collision risk |
| ERP is always stock source of truth | Marketplaces are eventual — prevents oversell from sync lag |
| Sync failures never block transactions | Stock integrity > marketplace consistency |
| Inline imports for circular dependency | Cleaner than restructuring entire module graph |
| Multi-currency stored at receipt FX rate | Prevents retroactive cost distortion from currency fluctuation |
| Backend tests written by Backend agent | Tests are part of the task, not a separate phase |
| Frontend tests: Vitest + RTL + MSW | Native Vite tooling, no E2E overhead while backend is still being built |
| Reviewer uses Claude (not DeepSeek) | Different model = genuine second opinion, catches what the implementer misses |
| No separate Tester agent | Backend/Frontend agents own their tests; Reviewer validates quality |
| No separate Planner agent | Orchestrator IS the planner — splitting adds handoff with no benefit |
# SHOPEE.md — Shopee Integration: Current State & Task Tracker

Last updated: 2026-05-24  
Branch: `dev/shopee-stock-sync`  
Baseline: 107 tests passing (Phase 9 complete — all Shopee phases done)

---

## Current State Per File

### `apps/omnichannel/vendor/shopee/stock_sync.py`
**Status: ✅ COMPLETE**

| Method | State |
|---|---|
| `sync_single_variant(variant_id, shop)` | ✅ Done — returns bool, writes SYNCED/FAILED log, catches ShopeeAPIError + Exception |
| `sync_all_variants(shop)` | ✅ Done — batches by item_id in groups of 50, catches broad Exception per chunk |
| `sync_batch(variant_ids, shop)` | ✅ Done — batches by item_id, groups of 50, logs exception on outer error |
| `_get_available_qty(variant_id)` | ✅ Done — filters by is_marketplace_visible=True, never negative |
| `_build_stock_payload(item_id, model_id, qty)` | ✅ Done |
| `_write_log(...)` | ✅ Done — wrapped in try/except, never raises |

---

### `apps/omnichannel/vendor/shopee/client.py`
**Status: ✅ COMPLETE**
- HMAC-SHA256 signing
- Auto token refresh (10-minute buffer)
- `update_stock()`, `update_price()`, `get()`, `post()`, `refresh_access_token()` all implemented

---

### `apps/omnichannel/vendor/shopee/models.py`
**Status: ✅ COMPLETE**
- `ShopeeShop` — credentials, token fields, marketplace FK, is_active
- `ShopeeWebhookLog` — raw webhook audit
- `ShopeeSyncLog` — job-level sync tracking
- `ShopeeStockSyncLog` — per-variant sync attempt log with SyncType.FULL / SyncType.SINGLE

---

### `apps/omnichannel/vendor/shopee/exceptions.py`
**Status: ✅ COMPLETE**
- `ShopeeAPIError(status_code, error_code, message)`
- `ShopeeAuthError(ShopeeAPIError)`

---

### `apps/omnichannel/vendor/shopee/factories.py`
**Status: ✅ COMPLETE**
- `ShopeeShopFactory`, `ShopeeWebhookLogFactory`, `ShopeeStockSyncLogFactory`

---

### `apps/omnichannel/vendor/shopee/management/commands/shopee_sync_stock.py`
**Status: ✅ COMPLETE**
- Uses `ShopeeStockSyncService`, try/except/finally, logs success and failure

### `apps/omnichannel/vendor/shopee/management/commands/shopee_push_products.py`
**Status: ✅ COMPLETE**
- try/except/finally — `ShopeeSyncLog` always finalized
- `status="failed"` when `pushed_count==0` and errors exist

### `apps/omnichannel/vendor/shopee/management/commands/shopee_update_products.py`
**Status: ✅ COMPLETE**
- try/except/finally — `ShopeeSyncLog` always finalized
- `status="failed"` when `updated_count==0` and errors exist

### `apps/omnichannel/vendor/shopee/management/commands/shopee_update_prices.py`
**Status: ✅ COMPLETE**
- try/except/finally — `ShopeeSyncLog` always finalized
- `sync_type="product_price"`, `status="failed"` when `updated_count==0` and errors exist

### `apps/omnichannel/vendor/shopee/views.py`
**Status: ✅ COMPLETE**
- All actions wired to correct service methods

---

### `apps/omnichannel/vendor/shopee/tests.py`
**Status: ✅ 107 tests, all passing**

Covers: webhook, order sync, shop/log APIs, sign utils, token refresh, auto-refresh, sync_single_variant, sync_all_variants, sync_batch, _get_available_qty, post-hook isolation, PO DELIVERED sync (with on_commit), management commands (success/failure/exception), product match (company isolation), product push, product update (view wiring), price sync (update_price_for_listing, missing-id guard, price command log, view action on_commit), order webhook e2e, source_platform assertion, order company isolation, no-warehouse guard, shipping label fetch, source_platform filter on SalesOrderList

---

### `apps/inventory/services/inventory_service.py`
**Status: ✅ COMPLETE for Phase 3**
- `record_single_stock_movement()` — calls `_trigger_shopee_sync()` at line 106
- `_trigger_shopee_sync(variant_id, company_id)` — inline import, filters MarketplaceConnection, try/except per shop, never raises

---

### `apps/purchasing/services/purchasing_service.py`
**Status: ✅ COMPLETE**
- Full PO status machine (DRAFT→ORDERED→SHIPPED→DELIVERED→COMPLETED)
- `_trigger_shopee_sync_batch` calls `sync_batch()` once per shop (not per-variant loop)
- Both call sites deferred via `transaction.on_commit()` — Shopee never pinged inside open transaction

---

## Remaining Phase 3 Tasks

| # | Task | Status |
|---|---|---|
| 3.1 | `sync_single_variant()` | ✅ DONE |
| 3.2 | Add `sync_batch(variant_ids, shop)` to stock_sync.py | ✅ DONE |
| 3.2a | Fix `shopee_sync_stock.py` broken ShopeeStockSyncer import | ✅ DONE |
| 3.2b | Fix `views.py` broken ShopeeStockSyncer import | ✅ DONE |
| 3.3 | Inventory post-hook `_trigger_shopee_sync` | ✅ DONE |
| 3.4 | Complete Phase 3 tests (4 missing) | ✅ DONE |

---

## Phase 4 Tasks

| # | Task | Status |
|---|---|---|
| 4.1 | Management command `shopee_sync_stock` | ✅ DONE |
| 4.2 | PO DELIVERED trigger in purchasing_service.py | ✅ DONE |
| 4.3 | Phase 4 tests (4 tests: PO sync trigger, exception resilience, command success log, command failure log) | ✅ DONE |

---

## Planned Phases Roadmap

| Phase | Goal | Status |
|---|---|---|
| 6 | Product Update Sync — when a Product/Variant is updated in ERP, push the change to Shopee (name, description, weight, price) | ✅ DONE |
| 7 | Pricing — update `selling_price` in ProductVariantMarketplace → push price update to Shopee; support Promo Toko (discounted_price) | ✅ DONE |
| 8 | Order Webhook — receive incoming Shopee orders via webhook, create SalesOrder in ERP, deduplicate | ✅ DONE |
| 9 | Manage Order — list orders ready to ship, print Shopee shipping label/receipt from ERP UI | ✅ DONE |

---

## Completed Tasks Log

| Task | Commit | Notes |
|---|---|---|
| Phase 1 — ShopeeClient + Auth | 90bcc61 | HMAC-SHA256, auto token refresh |
| Phase 2 — ShopeeStockSyncLog model | 96a4beb | Model + migration |
| Phase 3.1 — sync_single_variant | b0e4a21 | Returns bool, logs to ShopeeStockSyncLog |
| Phase 3.3 — inventory post-hook | b0e4a21 | _trigger_shopee_sync in InventoryService |
| Phase 4 — PO DELIVERED Shopee sync + management command tests | f0c7efe | _trigger_shopee_sync_batch in PurchaseOrderService, shopee_sync_stock command, 4 new tests |
| Phase 5A — Pull & Match (shopee_item_id / shopee_model_id) | 65058f1 | ShopeeProductMatchService, shopee_match_products command, 3 new tests |
| Phase 5B — Push Product ERP → Shopee | 18d3595 | Category.shopee_category_id migration, ShopeeProductPushService, shopee_push_products command, 3 new tests |
| Cross-phase Quality Fix — CRITICAL + MAJOR issues | dbde820 | C1: wire product update to view; C2: use sync_batch not loop; C3: on_commit for PO sync; M1-M5: log finalization, company filter, network exception handling |
| Phase 7 — Pricing Sync (ERP → Shopee) | 4779d05 | update_price in ShopeeClient, update_price_for_listing in ProductPushService, _trigger_shopee_price_update in ProductService, update_prices view action, shopee_update_prices command, 4 new tests |
| Phase 8 — Order Webhook company isolation + source_platform | a67aecd | _find_variant scoped to shop.company, source_platform=SHOPEE set on upsert, 4 integration tests |
| Phase 9 — Manage Order (shipping label + source_platform filter) | afd7b8b | get_shipping_document_result in client, shipping-document action on ShopeeShopViewSet, source_platform filter on SalesOrderViewSet, 3 tests |
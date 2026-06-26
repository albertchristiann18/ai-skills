# PO Enhancement Plan

Three agreed improvements to the Purchase Order workflow.
Read this before writing any spec for these items.

---

## Status

| Item | Status | Branch | Commit |
|---|---|---|---|
| 1 — Duplicate variant prevention | ✅ Done | `feat/purchase-orer-new-prouct-enh` | `c1603fb` |
| 2 — Detail page price auto-fill | ✅ Done | `feat/purchase-orer-new-prouct-enh` | `42e439e` |
| 3 — Freight allocation visibility + guard | ✅ Done | `feat/purchase-orer-new-prouct-enh` | `151d763` |

---

## Shared Context

Branch for all three: `feat/purchase-orer-new-prouct-enh`

### What is already built (do NOT re-implement)
- **Create modal price auto-fill**: `PurchaseOrderFormModal.tsx` stores `lastPriceData` keyed by variant ID. When currency changes, re-fills 0-price items. Same fallback on submit. Committed `48ce7ca`.
- **Freight COGS allocation (backend)**: `InventoryService._build_cogs_from_po()` in `apps/inventory/services/inventory_service.py` already allocates:
  - `shipping_fee` → by CBM ratio (uses `product.length × width × height / 1_000_000` in m³)
  - `delivery_fee` (RMB × exchange_rate) → by value ratio
  - `commission_fee` (IDR) → by value ratio
  - `cogs_amount = unit_price_idr + shipping_per_unit + delivery_per_unit + commission_per_unit`
  - This runs at DELIVERED status transition. The math is correct; the UI does not expose it.
- **Freight cost fields (backend + frontend)**: `PurchaseOrder` model already has `shipping_fee_per_cbm`, `cbm`, `delivery_fee` (RMB), `commission_fee_pct` (%), `commission_fee` (IDR, computed). The detail page already renders and edits these fields.
- **Product dimensions**: `Product` model has `length`, `width`, `height` (integers, cm, default 0). Used by inventory service for CBM calculation. If all three are 0, `cbm_per_unit = 0` → that item gets no shipping allocation (silently).

### Key file map
| File | Role |
|---|---|
| `mini-erp-backend/apps/purchasing/models.py` | `PurchaseOrder`, `PurchaseOrderDetail` models |
| `mini-erp-backend/apps/purchasing/serializers.py` | PO read/write serializers |
| `mini-erp-backend/apps/purchasing/services/purchasing_service.py` | Status transitions, price recalc |
| `mini-erp-backend/apps/inventory/services/inventory_service.py` | COGS layer creation at DELIVERED (lines ~685–850) |
| `mini-erp-frontend/src/pages/purchasing/PurchaseOrderDetailPage.tsx` | Main detail/edit page |
| `mini-erp-frontend/src/components/modals/PurchaseOrderFormModal.tsx` | Create modal |
| `mini-erp-frontend/src/features/purchasing/VariantSearchSelect.tsx` | Variant search dropdown |
| `mini-erp-frontend/src/hooks/usePurchasing.ts` | TanStack Query hooks for PO |
| `mini-erp-frontend/src/types/purchasing.ts` | PO TypeScript types |

---

## Item 1 — Duplicate Variant Prevention

**Problem:** In the create modal, adding the same variant twice creates two separate rows. The backend does not prevent this. Users hit this accidentally when adding many items.

**Scope:** Frontend only — `PurchaseOrderFormModal.tsx`.

**Behavior:**
- When `VariantSearchSelect.onSelect` fires with a variant ID that already exists in `order_details`:
  - Increment that row's `ordered_qty` by 1 (merge)
  - Show `toast.info('Qty merged with existing row for <variant label>')`
  - Do NOT add a new row
- This guard runs only in the create modal (detail page has a different add-item path — check if it applies there too and add the same guard if so)

**Edge cases:**
- Variant appears in multiple product groups: the check is by `product_variant_id`, not product group — merge regardless of group
- Quick-create flow: newly quick-created variants are always new, no guard needed

**Tests:** Add one test — `test_duplicate_variant_merges_qty_and_shows_toast` — in the PurchaseOrderFormModal test file.

---

## Item 2 — Detail Page Price Auto-fill on Currency Change

**Problem:** When a DRAFT PO is opened on the detail page with items that have 0 / null `unit_price_foreign`, and the user sets or changes the currency, prices do not auto-fill. The create modal does this (via `lastPriceData`), the detail page does not.

**Root cause:** The detail page's items come from the DB and don't carry `last_unit_price_foreign` / `last_currency` from the variant. The detail page has no equivalent of the create modal's in-memory `lastPriceData`.

**Scope:** Backend (serializer) + Frontend (detail page).

### Backend change
`PurchaseOrderDetailReadSerializer` (in `apps/purchasing/serializers.py`) must include two new read-only fields per item — joined from the variant, not stored on the detail:

```python
last_unit_price_foreign = serializers.SerializerMethodField()
last_currency = serializers.SerializerMethodField()

def get_last_unit_price_foreign(self, obj):
    return str(obj.product_variant.last_unit_price_foreign) if obj.product_variant.last_unit_price_foreign else None

def get_last_currency(self, obj):
    return obj.product_variant.last_currency
```

The variant must be `select_related` in the PO detail queryset (check if already done; add if missing).

### Frontend change
In `PurchaseOrderDetailPage.tsx`, when the `currency` field is saved/changed (in edit mode):
- Loop all `po.order_details` where `unit_price_foreign` is null / 0
- For each, check if `detail.last_currency === newCurrency` and `detail.last_unit_price_foreign` is non-null
- If yes, update that item's `unit_price_foreign` in the local edit state (the same `editValues` or form state the page already uses)
- Show `toast.info('Unit prices auto-filled from last purchase price')`  — one toast for all items, not per item

**Note:** This only updates the local form state. The user still needs to save the PO for the prices to persist.

**Tests:** 
- Backend: one test verifying `last_unit_price_foreign` and `last_currency` appear in the PO detail API response per item.
- Frontend: one test — simulated currency change triggers price fill for 0-price items, skips already-priced items.

---

## Item 3 — Freight Allocation Visibility + Dimension Guard

**Problem A — Invisible allocation:** The backend correctly allocates freight/delivery/commission into each item's COGS layer at DELIVERED. But the user sees no breakdown of what was allocated per item. They enter `shipping_fee_per_cbm` + `cbm` + `delivery_fee` + `commission_fee_pct` and those numbers disappear into COGS silently.

**Problem B — Silent dimension gap:** If a product has `length = 0` or `width = 0` or `height = 0`, its `cbm_per_unit = 0`, and zero shipping fee is allocated to it. No warning is shown. The user thinks the freight is being included in COGS but it is not.

**Scope:** Backend (serializer for per-item computed fields) + Frontend (display + guard).

### Backend change — per-item freight allocation fields
Add computed `SerializerMethodField` fields to `PurchaseOrderDetailReadSerializer`. These are only meaningful when the PO is DELIVERED or COMPLETED and all fee data is available. The computation mirrors the inventory_service logic exactly:

```
shipping_per_unit_idr  = (item_cbm / total_cbm) × shipping_fee / received_qty
delivery_per_unit_idr  = (item_value_idr / total_item_amount_idr) × delivery_fee_idr / received_qty
commission_per_unit_idr = (item_value_idr / total_item_amount_idr) × commission_fee / received_qty
cogs_per_unit_idr      = unit_price_idr + all three above
product_has_dimensions = product.length > 0 and product.width > 0 and product.height > 0
```

These require access to the parent PO (totals) and the sibling details (for total CBM and total value). The serializer context must include `po` or the view must pass it in `context={'po': po_instance}`.

Return as read-only fields. Return `null` when PO is not DELIVERED/COMPLETED or data is missing — the frontend hides the section in that case.

### Frontend changes

**A — Per-item freight breakdown strip (DELIVERED/COMPLETED only):**
Below each item row (same pattern as the stock strip under variant rows), show a compact read-only strip:
```
Shipping/unit: Rp 1,200  |  Delivery/unit: Rp 400  |  Commission/unit: Rp 200  |  COGS/unit: Rp 12,800
```
Only render if `cogs_per_unit_idr` is non-null.

**B — Dimension warning (SHIPPED and earlier, when shipping_fee_per_cbm is set):**
When `po.shipping_fee_per_cbm > 0` and any item's product has `product_has_dimensions = false`, show a yellow warning banner near the shipping fee fields:
```
⚠ N item(s) have no product dimensions — shipping fee not allocated to those items.
```
This tells the user to go set L×W×H on those products before marking DELIVERED.

**Tests:**
- Backend: one test — DELIVERED PO response includes non-null `shipping_per_unit_idr`, `cogs_per_unit_idr` per item.
- Backend: one test — PO with product that has 0 dimensions → `shipping_per_unit_idr = 0`, `product_has_dimensions = false`.
- Frontend: one test — warning banner renders when `shipping_fee_per_cbm > 0` and any item has `product_has_dimensions = false`.
- Frontend: one test — freight strip renders with correct values in DELIVERED state.

---

## Build Order and Gates

Build items in order: **1 → 2 → 3**. Each item must pass Reviewer APPROVED before moving to the next.

Item 1 is frontend-only and self-contained — fastest to ship.
Item 2 requires a backend serializer change before the frontend change — two executor runs.
Item 3 requires a backend serializer change before the frontend change — two executor runs.

Commit rule (from CLAUDE.md): every phase gets one commit. Update this file's status table in the same commit.

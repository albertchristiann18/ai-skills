# Big Plan: Sourcing Import Auto-Finalize + SKU Generation

---

## Core Architecture Decisions

### 1. Remove Draft Lines
`PurchaseOrderDetail.sourcing_item` FK and `draft_product_name` field are removed.
Every PO line always links to a real `ProductVariant`.
Adding a pool item to a PO creates the ProductVariant atomically if it doesn't exist yet.
Existing draft lines in the DB are deleted in the Phase 1 migration.

### 2. Pool = Staging Area (not a permanent catalog)
The pool holds items that have not yet been converted to products.
When a pool item is added to a PO → ProductVariant created (if needed) + PO line added → pool item DELETED.
Once a product exists in inventory, future POs add it by searching existing variants — not via the pool.

### 3. Re-import Detection
During `import_rows`, for each row the system checks whether a matching `ProductVariant` already exists:
- If `variant_code` provided → look up `ProductVariant.sku_variant_code`
- If no `variant_code` → match by `(product_name or supplier_link) + dim1_value + dim2_value`
If a match is found → store `variant_id` on the pool item (already exists on `SourcingPoolItem`).
When user adds this pool item to a PO → skip product creation, add PO line directly using stored `variant_id`.
Pool item still deleted after use.

### 4. Unused Pool Item Cleanup
`SourcingPoolItem` gets a `last_active_at` DateTimeField (set on creation, updated on re-import).
A management command (run via cron or manually) marks items `is_active=False` where
`last_active_at < now - 6 months`. Inactive items are hidden from the pool browser.

---

## BPR Approval Notes
- Existing draft lines on **PO-2026-006** will be deleted — data loss explicitly accepted
- Pool-as-catalog removal accepted — system is pre-launch, only developer has reviewed it
- **3 improvements approved and folded into phases below**

---

## Pool Item Lifecycle

```
Upload template
      ↓
import_rows: SourcingPoolItem created
  → if matching ProductVariant found: variant_id stored on pool item (existing product)
  → if no match: variant_id = None (new product needed)
      ↓
User opens PO → "Browse Pool" modal (shows is_used=False, is_active=True items)
      ↓
User selects → pre-finalize preview shown (table of PO lines to be created) → user confirms
      ↓
  Pool item has variant_id (existing product) → create PO line directly
  Pool item has no variant_id (new product)   → create ProductVariant + create PO line
  → Pool item marked is_used=True + used_at + used_in_po_id (soft-used, not hard-deleted)
      ↓
Items not added to any PO after 6 months → is_active=False (soft-deleted, hidden)
```

Pool items are **soft-used** (not hard-deleted) to preserve history.
The pool browser filters to `is_used=False AND is_active=True`.
Re-import always creates a new pool item — the old used one stays as history.

---

## Pool Item Grouping Rules (for new product creation)

### Product grouping (which pool items become the same Product)
1. Same `supplier_link` → same Product
2. Same `product_name` (when supplier_link blank) → same Product
3. Neither → one Product per pool item

### Variant sub-grouping (within a Product)
1. Same `image_url` within product group → same dim1 value (e.g. same color)
2. Explicit `dim1_value` column → overrides image grouping
3. Neither → single-dimension product (or single variant if also no dim2)

---

## SKU Structure
- `Product.sku_code`                = `{CategoryCode}-{seq:03d}` (e.g. `SEG-001`)
- `ProductVariant.sku_variant_code` = `{sku_code}-{dim2_abbrev}-{dim1_abbrev}` (e.g. `SEG-001-S-WHT`)
- `seq` = company-wide counter; increments per new Product across all categories
  (1st product SEG → `SEG-001`, 2nd product KNY → `KNY-002`, 3rd SWG → `SWG-003`)
- Suffix order: dim2 (Size) first, dim1 (Color) second
- Color values → `ColorAbbreviation` table; falls back to raw value if not found
- 1D product (no dim2): `{sku_code}-{dim1_abbrev}`

---

## Template Column Design
```
variant_code | product_name | category_code | dim1_key | dim1_value | dim2_key | dim2_value
| unit_price | discounted_price | order_qty | supplier_link | image_url | notes
```
- `variant_name` column removed (derived internally as `{dim1_value}-{dim2_value}`)
- `dim2_key`/`dim2_value` optional (blank = single-dimension product)
- Old `variant_name`-based template format no longer supported

---

## variant_code Behaviour

| Scenario | Action |
|----------|--------|
| `variant_code` filled, variant EXISTS | Store `variant_id` on pool item → add PO line directly on use |
| `variant_code` filled, variant DOESN'T EXIST, sku_code free | Create Product+Variant with supplied code as `sku_variant_code` |
| `variant_code` filled, variant DOESN'T EXIST, sku_code already belongs to another Product | **SKU Conflict popup** — user: add variant to existing product, or skip (pool-only) |
| `variant_code` AND dim values both filled, values MATCH | Proceed with variant_code, no popup |
| `variant_code` AND dim values both filled, values MISMATCH | **Dim Mismatch popup** — user picks which to trust |
| `variant_code` blank | Auto-generate sku_code + sku_variant_code from category + seq + dims |

---

## discounted_price = unit_price
Silently treated as no discount (`discounted_price = None`). Fixed in Phase 1.

---

## Phases

| Phase | Goal | Scope | Risk |
|-------|------|-------|------|
| 1 | Remove draft lines (model + migration + DB cleanup of PO-2026-006 drafts); `ColorAbbreviation` model + API; `is_used` + `used_at` + `used_in_po` + `last_active_at` + `is_active` + dim fields on `SourcingPoolItem` + cleanup command; template redesign (dim columns); update preview (parse dims, detect all soft issues, fix discounted_price=unit_price); update `import_rows` (store dims, variant detection, return `item_ids`) | Backend | H |
| 2 | `CompanyProductSequence` model; fix `Product.sku_code` to `{cat}-{seq}`; new `add-pool-items` endpoint (groups, creates ProductVariant + PO line atomically, marks pool items used, handles variant_code tracks + SKU conflicts); `resolve-sku-conflicts` endpoint; fix `create_product_with_variants` for get-or-create | Backend | H |
| 3 | Unified upload flow (missing colors → dim mismatch → missing product name → **pre-finalize preview** → confirm → SKU conflict); "Browse Pool" modal; remove all draft line UI; result screen with "X removed from pool" message; retry for failures; **batch color setup** accessible from Settings | Frontend | M |

**Process rule (all phases):**
QA Skeptic [PRE-BUILD] validates spec AND produces the full test case list (positive + negative + edge cases).
Orchestrator embeds those cases into TESTS REQUIRED before handing to executor.
Executor writes a unit/integration test for every case — no exceptions.

---

## Phase 1 — Backend: Draft Removal + Models + Template + Parse

### Remove draft lines
- Remove `sourcing_item` FK from `PurchaseOrderDetail`
- Remove `draft_product_name` field from `PurchaseOrderDetail`
- Migration: `DELETE FROM purchasing_purchaseorderdetail WHERE product_variant_id IS NULL`
- Remove `finalize_draft_line` view action + `PurchaseOrderService.finalize_draft_line`
- Remove `add_draft_line` view action

### `SourcingPoolItem` changes (migration)
New fields:
```python
dim1_key        CharField(max_length=100, blank=True, default="")
dim1_value      CharField(max_length=100, blank=True, default="")
dim2_key        CharField(max_length=100, blank=True, default="")
dim2_value      CharField(max_length=100, blank=True, default="")
last_active_at  DateTimeField(auto_now_add=True)
is_active       BooleanField(default=True)
is_used         BooleanField(default=False)
used_at         DateTimeField(null=True, blank=True)
used_in_po      ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=SET_NULL)
```
`variant_name` stays (derived from dims on import; kept for display).
`variant_id` FK already exists — used for re-import detection.
Pool browser queries: `is_used=False AND is_active=True`.

### New model: `ColorAbbreviation`
```python
company      ForeignKey(Company)
color_name   CharField(max_length=100)
abbreviation CharField(max_length=20)
Meta: unique_together = [("company", "color_name")]
```
Django admin: company-scoped.

### New API endpoints (SourcingPoolViewSet)
- `GET  /sourcing-pool/color-abbreviations/`  → list for current company
- `POST /sourcing-pool/color-abbreviations/`  → `{ color_name, abbreviation }`

### Inactive pool item cleanup command
`manage.py mark_inactive_pool_items`
Sets `is_active=False` where `last_active_at < now - 6 months`.
Designed to run via cron.

### Template redesign (`build_template_workbook`)
Replace `variant_name` column with `dim1_key`, `dim1_value`, `dim2_key`, `dim2_value`.
Update Guide sheet with worked 6-variant example (2 colors × 3 sizes).

### `parse_excel_preview` changes
- Read `dim1_key`, `dim1_value`, `dim2_key`, `dim2_value` per row
- Derive `variant_name` = `{dim1_value}-{dim2_value}` (or `{dim1_value}` if dim2 blank)
- `discounted_price == unit_price` → silently set to None
- Row errors (hard blocks):
  - `dim1_key` filled but `dim1_value` blank
  - `dim2_key` filled but `dim2_value` blank
  - Same `product_name`, inconsistent `dim1_key`/`dim2_key` across rows
  - Same `product_name`, inconsistent `category_code` across rows
  - `product_name` AND `supplier_link` both blank
  - `unit_price` blank
- Soft detections (not row errors — returned in response for popup handling):
  - `missing_colors`: dim values where key is color-like (`{"color","warna","colour"}`) and value not in `ColorAbbreviation` → `[{ color_name }]`
  - `missing_product_names`: rows where product_name blank AND variant_code blank → `[{ row, supplier_link, dim1_key, dim1_value, dim2_key, dim2_value, unit_price }]`
  - `dim_mismatches`: rows where variant_code AND dim values both filled AND dim-derived code ≠ variant_code → `[{ row, variant_code, dim_derived_code }]`

### `import_rows` changes
- Store `dim1_key`, `dim1_value`, `dim2_key`, `dim2_value` on `SourcingPoolItem`
- Derive and store `variant_name`
- Update `last_active_at = now()` on all created/updated items
- Re-import variant detection per row:
  - `variant_code` provided → query `ProductVariant.sku_variant_code`
  - No `variant_code` → query by `(product_name or supplier_link) + dim1_value + dim2_value`
  - If found → set `variant_id` on pool item
- Return `item_ids: [str]` alongside `created`, `updated`, `pool_id`

---

## Phase 2 — Backend: SKU Generation + Add-to-PO

### New model: `CompanyProductSequence`
```python
company  OneToOneField(Company)
next_seq IntegerField(default=1)
```
`get_next_and_increment(company)` → SELECT FOR UPDATE, read, increment, save, return.

### Fix `Product.sku_code` generation (all product creation)
`{category.category_code}-{seq:03d}` using `CompanyProductSequence`.

### Fix `ProductService.create_product_with_variants`
Get-or-create by `(company, sku_code)` with SELECT FOR UPDATE on existing product.

### SKU suffix generation utility
```python
def generate_variant_suffix(dim1_key, dim1_value, dim2_key, dim2_value, color_map) -> str:
    def abbrev(key, value):
        if key.lower() in {"color", "warna", "colour"}:
            return color_map.get(value.lower(), value)
        return value
    parts = []
    if dim2_value:
        parts.append(abbrev(dim2_key, dim2_value))   # Size first
    if dim1_value:
        parts.append(abbrev(dim1_key, dim1_value))   # Color second
    return "-".join(parts)
```

### New endpoint: `POST /purchase-orders/{id}/add-pool-items/`
Request body:
```json
{
  "item_ids": ["<ulid>", ...],
  "product_name_overrides": { "<item_id>": "Kanaya Pink Bunny" },
  "dim_mismatch_resolutions": { "<item_id>": "variant_code" | "dims" }
}
```
Logic:
1. Load `is_used=False, is_active=True` SourcingPoolItems by IDs, verify company ownership
2. Apply overrides and mismatch resolutions
3. For items with `variant_id` already set → create PO line directly → mark is_used=True
4. For remaining items, group by product identity (supplier_link → product_name → standalone)
5. Sub-group by image_url or explicit dim1_value within each product group
6. Load ColorAbbreviation map
7. Track A (explicit variant_code, new):
   - Derive sku_code; if existing product with that sku_code → add to `sku_conflicts`
   - Otherwise → create Product + Variant → create PO line → mark is_used=True
8. Track B (auto-generate):
   - get_next_and_increment → sku_code
   - Build all variants for product group → `create_product_with_variants` (get-or-create)
   - Create PO line for each → mark each pool item is_used=True, used_at=now, used_in_po=PO
9. Return `{ added, sku_conflicts, skipped }`

### Resolve SKU conflicts endpoint
`POST /purchase-orders/{id}/resolve-sku-conflicts/`
- `add_to_existing` → add variant to existing product + PO line + delete pool item
- `skip` → pool item stays (not deleted, not added)

---

## Phase 3 — Frontend: Unified Flow + Modal

### Unified import modal (replaces SourcingPoolImportModal)
Step 1: Download template
Step 2: Upload + Preview
  → Dim Mismatch popup (if any) — per-row: use variant_code or dims
  → Missing Colors popup (if any) — fill abbreviations → auto re-preview
Step 3: Confirm import (saves to pool, returns item_ids)
  → Missing Product Name popup (if any) — fill names or skip
Step 4: Add to PO → POST `/add-pool-items/`
  → SKU Conflict popup (if any) — add to existing or skip
  → Result display: "X items added to PO", skipped list, retry for errors

### "Browse Pool" modal
- Opened from "Browse Pool" button on PO page
- GET `/sourcing-pool/items/?supplier_id=&is_active=true` (no PO filter needed — pool items deleted on use)
- Select items → POST `/add-pool-items/` → same SKU Conflict popup path → result

### Remove all draft line UI
- Remove `showPoolBrowserAfterImport` state
- Remove `FinalizeDraftLineModal` component
- Remove "Finalize" button from PO lines
- Remove draft line rendering (New badge, draft indicators)
- Remove `useAddDraftLine` and `useFinalizeDraftLine` hooks

### Improvement: Pre-finalize preview step
Before calling `add-pool-items`, show a preview table:
- Columns: Product Name | SKU | Variants | Qty | Unit Price
- Grouped by product (rows collapsed per variant)
- "Confirm & Add to PO" button → calls endpoint
- "Back" button → returns to selection

### Improvement: Result screen
After `add-pool-items` succeeds:
- Toast: "X items added to PO (Y removed from pool)"
- Collapsible skipped list with reasons

### Improvement: Batch color setup (Settings page)
- New route: `/settings/color-abbreviations/`
- Table of all `ColorAbbreviation` entries for the company
- Add / edit / delete rows
- Also accessible from the Missing Colors popup via a "Manage all colors →" link

---

## Full Use Case Table (BPR — feeds TESTS REQUIRED in each phase spec)

| Case | Input | Expected behaviour |
|------|-------|--------------------|
| ✅ Happy path — new 2D product, all dims, color known | Full template, 6 variants | 1 Product + 6 Variants created, 6 PO lines added, pool items deleted |
| ✅ 1D product | dim1 only, no dim2 | Single-dimension product; SKU = `{cat}-{seq}-{dim1_abbrev}` |
| ✅ No dims, no image_url | Just price + supplier_link | 1 Product + 1 Variant; pool item deleted |
| ✅ variant_code exists in DB | variant_code matches existing variant | `variant_id` stored on pool item; PO line created directly; pool item deleted |
| ✅ Re-import same item (variant exists) | Same supplier_link + dims, variant already in DB | pool item updated, `variant_id` stored; no product duplication |
| ✅ Re-import same item (variant doesn't exist) | Same template row, product not yet created | pool item updated, last_active_at refreshed, proceeds as new |
| ✅ Same supplier_link, multiple variants, 6 rows | 6 rows same supplier_link | Grouped as 1 Product with 6 Variants |
| ✅ Same image_url sub-grouping | White-S/M/L share image, Blue-S/M/L share different image | White group = dim1=White; Blue group = dim1=Blue |
| ✅ product_name fallback grouping | No supplier_link, same product_name | Grouped as 1 Product |
| ✅ discounted_price = unit_price | Both 15.3 | Treated as no discount, no error |
| ✅ New category_code | Not in DB | Auto-created |
| ✅ product_name blank, user fills popup | Popup: "Kanaya PB" | Proceeds as normal |
| ✅ product_name blank, same supplier_link, no name in popup | 3 rows same supplier_link | Auto-grouped as 1 product |
| ✅ Color missing, user fills popup | "Dusty Rose" → "DSR" | Re-preview, proceeds cleanly |
| ✅ SKU conflict, user chooses add_to_existing | sku_code exists as "Old Product" | Variant added to existing product; PO line added; pool item deleted |
| ✅ Dim mismatch, user picks variant_code | Mismatch detected | variant_code used; proceeds |
| ✅ Unused pool item after 6 months | last_active_at old | is_active=False; hidden from pool browser |
| ⚠️ Color missing, user skips | No abbreviation saved | Raw value used in SKU |
| ⚠️ product_name blank, user skips popup | Skip checkbox | Pool item stays active; NOT added to PO |
| ⚠️ SKU conflict, user skips | action=skip | Pool item stays; not added to PO |
| ⚠️ Partial failure (one group errors) | DB exception one group | Other groups succeed; failed group returned with retry |
| ❌ dim1_key filled, dim1_value blank | dim1_key="Color", dim1_value="" | Row error |
| ❌ dim2_key filled, dim2_value blank | dim2_key="Size", dim2_value="" | Row error |
| ❌ Inconsistent dim keys for same product | Row 1 dim1_key=Color, Row 2 dim1_key=Material | Row error |
| ❌ Inconsistent category for same product | Same product_name, different category_code | Row error |
| ❌ unit_price blank | — | Row error |
| ❌ product_name AND supplier_link both blank | — | Row error |
| ❌ Re-add already-deleted pool item | item_id not found | 404 returned; item was already used |
| ❌ Concurrent add-to-PO same pool items | Race condition | SELECT FOR UPDATE prevents duplicate PO lines |

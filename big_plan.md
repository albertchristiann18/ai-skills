# Big Plan — Sourcing Pool for PO New Items

## Problem
When placing a PO for new (uncatalogued) products, users must either create products
first (slow) or use QuickCreate (one item at a time). For batches of 10–40 supplier
items, neither path scales. Users need to: capture a full supplier catalogue, pick from
it to build a PO, and finalize (create) products only when goods are delivered.

## Concept
A **Sourcing Pool** is a persistent per-supplier staging area. Users import candidate
items via Excel, browse and pick from the pool when creating a PO, and finalize each
draft PO line into a real Product+Variant before the PO can advance to DELIVERED.

## Decisions locked in
- Pool is per-supplier per-company. One pool per supplier, auto-created on first import.
- New Excel upload merges into existing pool: match on (product_name + variant_name),
  update price/details if found, add as new if not found.
- When browsing the pool to build a PO, the UI shows ALL items (previous + newly uploaded)
  with "New" badges on items from the latest upload.
- Images are downloaded async to R2 after import confirm. Selection UI shows thumbnail
  or spinner (if still downloading) or broken-link icon (if failed).
- Draft PO lines are linked to a SourcingPoolItem instead of a ProductVariant.
- Hard gate at DELIVERED: all draft lines must be finalized (converted to real
  Product+Variant) before stock can enter the warehouse.
- When a sourcing item is added to a PO, it stays in the pool (available for future POs).
  `times_ordered` counter increments.

---

## Phase Table

| Phase | Goal | Backend / Frontend / Both | Risk |
|---|---|---|---|
| 1 | `SourcingPool` + `SourcingPoolItem` models, Supplier FK, merge-on-import logic, Excel template download API, Excel upload + preview + confirm API | Backend | M |
| 2 | Async image download from URL → R2 on import confirm; image proxy endpoint for pool item thumbnails | Backend | H |
| 3 | `PurchaseOrderDetail.product_variant` made nullable; `sourcing_item` FK added; draft line validation; hard gate blocks DELIVERED if any draft lines exist; `finalize_draft_line` service method auto-creates Product+Variant from pool item data | Backend | H |
| 4 | In PO create/edit modal: "Import from Excel" button → template download → upload → preview table (valid/error rows) → confirm → merge into pool → pool browser grouped by product_name (collapsible rows, group thumbnail, variant count, "N New" badge on group if any variant is new, per-variant checkbox + qty input, "Add to PO") | Frontend | M |
| 5 | Draft lines shown in PO detail page with "Draft" badge; "Finalize" flow before DELIVERED: per-line confirmation modal pre-filled from pool item data (name, category, photo already downloaded); on confirm auto-creates Product+Variant and links it; gate cleared when all lines finalized | Frontend | M |

---

## Data Model (reference for phases 1 + 3)

### New: SourcingPool
```
id, company, supplier (FK → Supplier), cdate, udate
```
One pool per supplier per company. Auto-created on first import.

### New: SourcingPoolItem
```
id, company, pool (FK → SourcingPool)
product_name (CharField)
variant_name (CharField)
category (FK → Category, nullable)
unit_price (DecimalField)
discounted_price (DecimalField, nullable)
qty_suggested (IntegerField, nullable)
supplier_link (URLField, nullable)
image_url (URLField, nullable)             ← original CDN URL from Excel
image_file (FileField, nullable)           ← R2 path after async download
image_download_status: PENDING/DONE/FAILED (TextChoices)
notes (TextField, nullable)
times_ordered (IntegerField, default=0)
cdate, udate
```
Unique together: (pool, product_name, variant_name) — enforces merge-not-duplicate rule.

### Changed: PurchaseOrderDetail
```
product_variant (FK → ProductVariant, null=True)     ← was required, now nullable
sourcing_item (FK → SourcingPoolItem, null=True)     ← new
draft_product_name (CharField, blank=True)            ← display label when no variant yet
```
Check constraint: exactly one of (product_variant, sourcing_item) must be non-null.

---

## Excel Template Columns (Sheet 1: Items)

| Column | Required | Notes |
|---|---|---|
| product_name | Yes | Same value across rows = same product, different variants |
| variant_name | Yes | e.g. "Red / L" or "Default" for single-variant products |
| category_code | Yes | Must match a code in Sheet 2: Categories |
| unit_price | Yes | Number (supplier currency) |
| discounted_price | No | Number |
| qty_suggested | No | Integer |
| supplier_link | No | URL to supplier product page |
| image_url | No | Image URL — downloaded async to R2 after confirm |
| notes | No | Free text |

Sheet 2: Categories — auto-populated from live Category table (code + name).

---

## API Endpoints (reference for phase 1 + 2)

```
GET  /api/purchasing/sourcing-pool/?supplier=<id>
       → returns pool + all items for that supplier

GET  /api/purchasing/sourcing-pool/template/?supplier=<id>
       → returns Excel template file (with Categories sheet populated)

POST /api/purchasing/sourcing-pool/preview/
       body: { supplier_id, file (multipart) }
       → returns { valid: [...], errors: [...] } — does NOT commit

POST /api/purchasing/sourcing-pool/import/
       body: { supplier_id, rows: [...] }
       → merges rows into pool, queues image downloads, returns updated pool

GET  /api/purchasing/sourcing-pool/item/<id>/image/
       → proxies the R2 image (for thumbnail display)
```

---

## Phase Status

| Phase | Status |
|---|---|
| 1 — Backend: SourcingPool models + Excel API | ✅ Done |
| 2 — Backend: Async image download → R2 | ⬜ Not started |
| 3 — Backend: Draft PO line + finalize service | ⬜ Not started |
| 4 — Frontend: Import modal + pool browser in PO create | ⬜ Not started |
| 5 — Frontend: Draft lines in PO detail + finalize flow | ⬜ Not started |

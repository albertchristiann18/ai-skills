# Big Plan — Shopee-style Variant Management + Per-Color PDF Images

## Build Order & Rationale

1. **Phase A** (backend model) first — establishes `dim1_key`/`dim2_key` fields that the finalize flow needs.
2. **Phase D** (new SKU import) second — sourcing pool accepts rows with no `product_name`, groups by `supplier_link`; finalize modal uses Phase A's dimension fields so products are created correctly from day 1.
3. **Phase B** (product edit Variasi UI) — enhances editing experience but doesn't block the import flow.
4. **Phase C** (PDF grouping fix) — lowest risk, depends only on Phase A's serializer output.

## Phase Table

| Phase | Goal | Scope | Risk |
|---|---|---|---|
| A | New `ProductDimensionImage` model (image per dim value); `dim1_key`, `dim2_key`, `dim1_options`, `dim2_options` fields on Product; endpoint to upload/delete dimension image; PO detail serializer returns dimension image as `product_photo_url` | Backend | M |
| D | Sourcing pool accepts Excel rows with empty `product_name`; groups pool browser by `supplier_link` (header = truncated URL) when name is absent; finalize modal gains product name + Variasi1/Variasi2 dimension inputs so new products are created with dim fields set correctly | Backend + Frontend | H |
| B | Product edit page: Variasi1/Variasi2 name inputs + text-only option chips with drag-and-drop reorder; ⇅ swap with confirm dialog; Daftar Variasi grouped table (rowspan image upload per Variasi1 value, "Terapkan ke semua" per group) | Frontend | H |
| C | PDF image integration: `groupBySubGroup` uses `product_dim1_key` from PO variant data so Group by selector defaults to the correct dimension; per-dim-value image flows through automatically via updated serializer | Frontend | L |

## Status

| Phase | Status | Commit |
|---|---|---|
| A — Backend dimension model + serializer | ✅ Done | feat: Phase A variant mgmt — ProductDimensionImage model + dim fields + PO serializer |
| D — New SKU import (empty product_name, group by supplier_link, finalize with dims) | ✅ Done | feat(purchasing): Phase D frontend — unnamed pool items + finalize dim inputs |
| B — Product edit variant UI | ⬜ Pending | — |
| C — PDF image + default grouping fix | ✅ Done | feat(purchasing): Phase C — PDF defaults Group By to dim1_key; per-subgroup dimension images |

## Key Files

| File | Touched by |
|---|---|
| `mini-erp-backend/apps/inventory/models.py` | A |
| `mini-erp-backend/apps/inventory/serializers.py` | A |
| `mini-erp-backend/apps/inventory/services/product_service.py` | A |
| `mini-erp-backend/apps/inventory/views.py` | A |
| `mini-erp-backend/apps/inventory/urls.py` | A |
| `mini-erp-backend/apps/inventory/factories.py` | A |
| `mini-erp-backend/apps/inventory/tests.py` | A |
| `mini-erp-backend/apps/purchasing/serializers.py` | A |
| `mini-erp-backend/apps/purchasing/services/sourcing_service.py` | D |
| `mini-erp-backend/apps/purchasing/tests.py` | D |
| `mini-erp-frontend/src/features/purchasing/components/FinalizePoolLineModal.tsx` | D |
| `mini-erp-frontend/src/features/purchasing/components/PoolBrowser.tsx` | D |
| `mini-erp-frontend/src/features/purchasing/components/PoolProductGroup.tsx` | D |
| `mini-erp-frontend/src/features/purchasing/types.ts` | D |
| `mini-erp-frontend/src/pages/inventory/ProductEditPage.tsx` | B |
| `mini-erp-frontend/src/features/purchasing/purchaseOrderPDFUtils.ts` | C |
| `mini-erp-frontend/src/features/purchasing/PurchaseOrderExportModal.tsx` | C |

## Phase A Details (reference)

### New model: ProductDimensionImage
```python
class ProductDimensionImage(TimeStampedModel):
    product   = ForeignKey(Product, on_delete=CASCADE, related_name="dimension_images")
    dim_key   = CharField(max_length=100)   # e.g. "Warna", "Color"
    dim_value = CharField(max_length=100)   # e.g. "White", "Pink"
    photo     = FileField(upload_to="variants/dimension_images/")

    class Meta:
        unique_together = ["product", "dim_key", "dim_value"]
```

### New fields on Product
Check `variant_options` field first — it may overlap. Then add as needed:
- `dim1_key: CharField(max_length=100, blank=True, default='')` — Variasi1 dimension name
- `dim2_key: CharField(max_length=100, blank=True, default='')` — Variasi2 dimension name
- `dim1_options: JSONField(default=list)` — ordered Variasi1 values e.g. `["White", "Pink"]`
- `dim2_options: JSONField(default=list)` — ordered Variasi2 values e.g. `["S", "M", "L", "XL"]`

### Endpoints
```
POST   /api/inventory/products/{id}/dimension-image/
         body: dim_key, dim_value, photo (multipart)
         → creates or replaces ProductDimensionImage for (product, dim_key, dim_value)

DELETE /api/inventory/products/{id}/dimension-image/
         body: dim_key, dim_value
         → removes the image
```

### PO detail serializer update
`PurchaseOrderDetailSerializer.get_product_photo_url()` fallback chain:
1. Check `ProductDimensionImage` for (product, variant.product.dim1_key, variant.variant_values[dim1_key])
2. Else variant.photo
3. Else first gallery photo
4. Else product_photo

Also add `product_dim1_key: str` field to `PurchaseOrderDetail` serializer output — taken from `variant.product.dim1_key`. Used by frontend to default the Group by selector.

## Phase B Details (reference)

### Variasi setup area (top of variant section)
- Variasi1 row: name input + text-only option chips + [× Remove]
- Variasi2 row: name input + text-only option chips + [× Remove]
- ⇅ Swap button between rows → confirmation dialog
- [+ Tambah Variasi] (max 2 total)

### Option chips — drag-and-drop reorder
- Each chip: value text + drag handle + × delete
- Drag library: check if `@dnd-kit/sortable` is already installed; if not use `@hello-pangea/dnd` or HTML5 drag events
- Reordering updates `dim1_options` / `dim2_options` order
- Daftar Variasi table row order mirrors option order

### Swap behavior
- Dialog: "Tukar Variasi 1 (Warna) ↔ Variasi 2 (Ukuran)? Foto variasi akan dikaitkan ke Variasi 1 yang baru."
- On confirm: `dim1_key ↔ dim2_key`, `dim1_options ↔ dim2_options`
- `ProductDimensionImage` records for old dim1_key are deleted (images reset — user must re-upload for new grouping)
- Table regroups with new Variasi1 as the grouping column

### Daftar Variasi grouped table
```
┌──────┬──────────┬─────────┬──────────────┬────────┬───────────┐
│ Foto │  Warna   │ Ukuran  │   Harga      │  Stok  │    SKU    │
├──────┼──────────┼─────────┼──────────────┼────────┼───────────┤
│      │          │   S     │ [   17.50  ] │ [  5]  │ [WH-S]   │
│[img] │  White   │   M     │ [   17.50  ] │ [  10] │ [WH-M]   │
│      │          │   L     │ [   17.50  ] │ [  10] │ [WH-L]   │
│      │     [Terapkan ke semua: Harga ____] [Stok ____] [Apply]│
├──────┼──────────┼─────────┼──────────────┼────────┼───────────┤
│[img] │  Pink    │   S     │ ...                               │
└──────┴──────────┴─────────┴──────────────┴────────┴───────────┘
```
- Foto cell: rowspan = number of Variasi2 options; click to upload/replace; × to remove
- Upload fires `POST /dimension-image/`; remove fires `DELETE /dimension-image/`
- "Terapkan ke semua" row: price input + stock input + Apply button → fills all rows in group

## Phase D Details (reference)

### Backend changes — sourcing_service.py
- `REQUIRED_COLUMNS` stays `{"variant_name", "unit_price"}` — `product_name` becomes optional
- Blank-row skip: a row is blank only if ALL of `product_name`, `variant_name`, `unit_price`, `variant_code`, `supplier_link`, `image_url` are empty
- Validation: if `product_name` is empty AND `supplier_link` is empty → error ("product_name or supplier_link is required")
- Unique key for merge changes: `(supplier_link or product_name, variant_name)` — same supplier_link + same variant_name = same item
- `import_rows()` stores a null `product_name` if absent (model field already nullable? check current model)
- New `product_name_derived` flag in row output: `True` when product_name was empty and supplier_link was used as group key

### Pool browser grouping (frontend)
- Group header: if `product_name` is non-empty → show `product_name` (current behaviour)
- If `product_name` is empty → show `supplier_link` truncated to 60 chars + "Unnamed" badge
- Items without `supplier_link` or `product_name` are invalid (blocked at import, should never reach browser)

### Finalize modal (frontend)
The existing `FinalizePoolLineModal` currently pre-fills product name from `pool_item.product_name`.

New fields when `product_name` is null:
- **Product name input** (required, text) — user must fill this in
- **Variasi1 name** (optional, text) — e.g. "Warna" (maps to `dim1_key` on Product)
- **Variasi1 value** (optional, text) — e.g. "Putih" (maps to `dim1_options[0]` and the variant's value)
- **Variasi2 name** (optional, text) — e.g. "Ukuran"
- **Variasi2 value** (optional, text) — e.g. "M"
- Category (already exists)

On confirm → calls existing finalize endpoint; endpoint updated to accept `dim1_key`, `dim1_value`, `dim2_key`, `dim2_value` and set them on the Product + append to `dim1_options`/`dim2_options`.

When `product_name` is already set → finalize modal unchanged (existing behaviour).

### Gate before ORDERED
Unchanged — all draft lines must be finalized before ORDERED. Draft lines with null `product_name` in the pool item are exactly the same gate as existing draft lines.

## Phase C Details (reference)

### groupBySubGroup default dimension
`PurchaseOrderDetail` now includes `product_dim1_key`. In `PurchaseOrderExportModal`:
- `initialGroupByKey` should prefer `product_dim1_key` from the first order detail
  over the current heuristic of `dimensionKeys[1]`
- If all order details share the same `product_dim1_key`, use that as default
- If mixed (multiple products with different dim1_keys), fall back to current heuristic

### Image proxy
`get_product_photo_url` in PO serializer already returns the dimension image URL after Phase A.
`fetchPhotoViaProxy(productId)` currently fetches `/product/{id}/photo-proxy/` which returns
the product-level photo. After Phase A this proxy endpoint needs to be updated to also check
`ProductDimensionImage` — or a new proxy route
`/product/{id}/dimension-image-proxy/?dim_key=...&dim_value=...` is added.
Decide in Phase C spec after reading Phase A implementation.

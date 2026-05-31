# DASHBOARD.md — ERP Dashboard Roadmap

Last updated: 2026-05-27

---

## The Goal

The owner currently operates the business across 5 Google Sheets — purchase orders,
replenishment planning, stock closing, cash flow, and sales. This document tracks the
plan to replace all of them with ERP dashboards, covering both the backend gaps that
need to be closed first and the frontend phases that build the actual views.

---

## Sheet → ERP Dashboard Mapping

| Google Sheet | Business Purpose | ERP Dashboard |
|---|---|---|
| PO Tracking | Full history of all POs: logistics, costs, COGS ratio | **D1 — PO Dashboard** |
| PO Creation / Replenishment Planner | SOH + incoming + DOI + suggestion qty + COGS estimate per SKU variant | **D3 — PO Planning Tool** |
| Kartu Stok (Stock Card) | Monthly stock closing: Beginning → In → Out → Adj → After per SKU | **D4 — Stock Closing Report** |
| Cash Flow (BCA Ledger) | All money in/out: orders, shipping, marketing, salary, equity, loans | **D5 — Finance Dashboard** |
| Sales Export (Desty/Shopee) | Shopee order list + SKU-level AVG sales per variant | **D2 — Sales Dashboard** |

---

## Backend Gaps to Close First

These are the backend changes required before the relevant dashboards can be built.
All other backend models (purchasing, inventory, sales, finance) are already complete.

| ID | Change | Affects | Effort | Status |
|---|---|---|---|---|
| B1 | Add `forecast_delivery_date`, `forecast_cbm`, `forecast_shipping_fee` to `PurchaseOrder` + migration | D1, D3 | Small | ✅ Done |
| B2 | New `/api/inventory/avg-sales/` endpoint — AVG sales/day per variant over a configurable date range (7d / 30d) | D2, D3 | Medium | ✅ Done |
| B3 | New `/api/purchasing/replenishment/` endpoint — single response combining SOH + open incoming POs + AVG sales per variant | D3 | Medium | ✅ Done |
| B4 | Add `CashTransaction` model for non-sales inflows: equity injections, founder loans, bank interest, supplier refunds | D5 | Small | ✅ Done |
| B5 | Add `commission_fee_rmb` field to `PurchaseOrder` — store commission in original RMB (not just IDR) | D1 | Trivial | ✅ Done |
| B6 | Add read-only `/stock-movements/` endpoint with warehouse + date range filters (StockMovement model exists, API missing) | D4 | Trivial | ✅ Done |

---

## Gap Analysis: Sheets vs Backend Models

### D1 — PO Dashboard vs `PurchaseOrder` model

**Already covered:**
`invoice_number`, `invoice_date`, `delivery_order_number`, `delivery_date`, `status`,
`forwarder_name`, `shop_services`, `commission_fee_pct`, `commission_fee`, `exchange_rate`,
`cbm`, `weight`, `shipping_fee`, `shipping_fee_per_cbm`, `total_ordered_qty`,
`total_item_amount`, `procure_amount`, `refund_amount`, `total_amount`,
`cost_ratio_cogs()`, `get_shipping_per_qty()`, all file attachment fields.

**Gaps:**

| Sheet Field | Decision |
|---|---|
| `forecast_delivery_date` | Add to model → B1 (needed while PO is ORDERED/SHIPPED) |
| `forecast_cbm` | Add to model → B1 |
| `forecast_shipping_fee` | Add to model → B1 |
| `forecast_total_fee`, `forecast_ratio_cogs` | Skip — derive from the 3 forecast fields above |
| `Lead Time` | Derive from `delivery_date - cdate`, no need to store |
| `CBM / QTY` | Derive from `cbm / total_ordered_qty` |
| `shipping_1688` (RMB) | Map to `delivery_fee` — same concept, renamed in sheet |
| `commission in RMB` | Add `commission_fee_rmb` → B5 |

---

### D2 — Sales Dashboard vs `SalesOrder` / `SalesOrderItem`

**Already covered:**
`status`, `source_platform`, `customer_name`, `shipping_fee`, `total_marketplace_fee`,
`net_revenue`, `gross_profit`, `total_cogs`, `order_date`, `courier_name`,
`SalesOrderItem.actual_cogs_per_unit`, `actual_cogs_total`, `selling_price`,
`commission_fee`, `service_fee`.

**Note:** The Desty/Shopee export shows `HPP (COGS) = 0` because Desty doesn't track COGS.
The ERP stores real FIFO COGS — this dashboard will be more accurate than the sheet.

**Gaps:**

| Sheet Field | Decision |
|---|---|
| AVG Sales/day per variant | Needs live API → B2 |
| Cancellation rate | Frontend compute — `CANCELLED count / total` |
| Payment method | Skip — not operationally needed in ERP |

---

### D3 — PO Planning Tool vs `PurchaseOrderDetail`

**Already covered:**
`unit_price_foreign`, `discounted_unit_price_foreign`, `ordered_qty`, `received_qty`,
`incoming_qty`, `avg_sales` (PO-creation snapshot), `stock_on_hand`, `supplier_link`,
`remarks`, `unit_price_base`, `total_price_foreign`, `total_price_base`.

**Gaps:**

| Sheet Field | Decision |
|---|---|
| AVG Sales 7d / 30d toggle | `avg_sales` snapshot isn't enough — needs live API → B2 |
| Combined replenishment view | Needs aggregation endpoint → B3 |
| `Suggestion Order QTY` | Frontend compute — based on DOI target and AVG sales |
| `Upcoming QTY` | Frontend compute — `SOH + Incoming - (AVG × days)` |
| `DOI Upcoming` | Frontend compute — `Upcoming QTY / AVG Sales` |
| `DOI per SKU`, `AVG Sales per SKU` | Frontend compute — roll up across sizes |
| `COGS Est.`, `COGS After Disc` | Frontend compute — `QTY × Price × exchange_rate × cogs_ratio` |
| Exchange rate editable until SHIPPED | Business rule — lock field at SHIPPED status transition |
| Image per line item | Use `Product.product_photo` |

---

### D4 — Stock Closing Report vs `StockMovement`

**No backend gaps.** All fields are derivable from `StockMovement`:
- `Beginning QTY/Value` = `balance_before` on first movement in month
- `In QTY/Value` = sum of INBOUND movements
- `Out QTY/Value` = sum of OUTBOUND movements
- `Adjustment QTY/Value` = sum of ADJUSTMENT movements
- `After QTY/Value` = `balance_after` on last movement in month

Pure reporting view — needs one aggregation API endpoint, no new model fields.

---

### D5 — Finance Dashboard vs `finance` models

**Already covered:**
`Expense` + `ExpenseCategory` covers all operational outflows (marketing, ops, salary).
`AccountsPayable` + `PaymentRecord` covers supplier payments.
`AccountsReceivable` covers marketplace settlement tracking.

**Gaps:**

| Sheet Category | Decision |
|---|---|
| `In (In)` — equity chip-ins, founder loans | Add `CashTransaction` model → B4 |
| `In (Others)` — bank interest, supplier refunds | Add `CashTransaction` model → B4 |
| `In (Sales)` — Shopee bulk withdrawal events | Bulk bank withdrawal ≠ per-order AR. Handle via `CashTransaction` → B4 |
| `Out (Salary)`, `Out (Marketing)`, `Out (Ops)` | Already covered by `Expense` + `ExpenseCategory` ✅ |

---

## Dashboard Phases

### D1 — PO Dashboard
**Replaces:** PO Tracking sheet
**Backend needed first:** B1, B5
**Complexity:** Low | **Est. effort:** 2–3 days

Views:
- PO list table: invoice no, status badge, dates (actual + forecast), forwarder,
  exchange rate (editable until SHIPPED), CBM, QTY, total amount, COGS ratio %, shipping/qty
- Filters: status, date range, forwarder
- PO detail page: all header fields + line items (SKU, ordered qty, received qty, unit price RMB/IDR)
- File attachment viewer (PO invoice, DO, packing list)

**Status:** ✅ Done — branch `feature/erp-dashboards`

---

### D2 — Sales Dashboard
**Replaces:** Desty/Shopee export sheet
**Backend needed first:** B2
**Complexity:** Medium | **Est. effort:** 2–3 days

Views:
- SKU-level summary: variant code, total sales, AVG sales/day (7d / 30d toggle)
- Order list: order number, date, status, SKU, qty, paid price, platform fee, net revenue,
  real FIFO COGS (better than sheet's zero), gross profit
- Filters: date range, status, source platform (Shopee / TikTok / Manual)
- Daily sales volume bar chart
- Cancellation rate indicator

**Status:** ✅ Done — branch `feature/erp-dashboards`

---

### D3 — PO Planning / Replenishment Tool
**Replaces:** PO Creation / Replenishment Planner sheet
**Backend needed first:** B1, B2, B3
**Complexity:** High — most complex feature | **Est. effort:** 4–5 days

This is the crown jewel. Replaces the most manual and formula-heavy sheet.

Views (per SKU variant — color × size rows):
- Product info: name, category, supplier, SKU code, 1688 link, thumbnail
- Stock: SOH, Incoming QTY, Received, Gap (Incoming - Received)
- Sales velocity: AVG Sales/day per variant + rolled up per product (7d / 30d toggle)
- Planning: Upcoming QTY, DOI, Suggestion Order QTY (all computed live in frontend)
- Order input: editable Order QTY field per variant
- COGS preview: Total RMB, Total IDR, COGS Est., COGS After Disc (computed live)

Page-level controls:
- Exchange rate (RMB → IDR) — **editable until PO status = SHIPPED, locked after**
- COGS ratio % — editable
- AVG Sales window: 7 days / 30 days toggle
- DOI target (days) input — drives Suggestion Order QTY formula

Bottom summary panel:
- Grouped by category and supplier: Order QTY, Total RMB, Total IDR
- "Create Draft PO" button — creates a `PurchaseOrder` with all planned qtys as `PurchaseOrderDetail` rows

Key formulas (frontend computed):
```
Upcoming QTY   = SOH + Incoming QTY - (AVG Sales/day × DOI target)
DOI current    = (SOH + Incoming QTY) / AVG Sales/day
Suggestion QTY = max(0, ceil(-Upcoming QTY))   → top up to reach DOI target
COGS Est.      = Order QTY × Price RMB × exchange_rate × (1 + cogs_ratio)
COGS After Disc = Order QTY × Price Disc RMB × exchange_rate × (1 + cogs_ratio)
```

**Status:** ✅ Done — branch `feature/erp-dashboards`

---

### D4 — Stock Closing Report
**Replaces:** Kartu Stok sheet
**Backend needed first:** B6
**Complexity:** Medium | **Est. effort:** 2–3 days

Views:
- Month + warehouse selector
- Table per SKU variant:
  Beginning QTY / Value → In QTY / Value → Out QTY / Value → Adjustment QTY / Value → After QTY / Value
- Totals row per product group
- Export to CSV / Excel (replaces the sheet's manual format)

**Status:** ✅ Done — branch `feature/erp-dashboards`

---

### D5 — Finance / Cash Flow Dashboard
**Replaces:** BCA Cash Flow Ledger sheet
**Backend needed first:** B4
**Complexity:** Medium-high | **Est. effort:** 3–4 days

Views:
- Transaction ledger: date, description, type (In / Out), category, amount IDR
- In categories: Sales (marketplace settlements), Capital (equity / loans), Others
- Out categories: Order, Shipping, Marketing, Ops, Salary, Others
- Monthly summary: total In vs Out by category, running balance
- Simple P&L: Revenue → COGS → Gross Profit → Expenses → Net

**Status:** ✅ Done — branch `feature/erp-dashboards`

---

## Build Order

```
B1 + B5  ──────────────────────────────────────────────► D1 PO Dashboard
B2  ───────────────────────────────────────────────────► D2 Sales Dashboard
B1 + B2 + B3  ─────────────────────────────────────────► D3 PO Planning Tool
B6  ────────────────────────────────────────────────────► D4 Stock Closing Report
B4  ───────────────────────────────────────────────────► D5 Finance Dashboard
```

**Recommended sequence:**
1. B1 + B5 → D1 (fastest win — PO data is richest and most manual today)
2. B2 → D2 (data already live from Shopee webhook)
3. B3 → D3 (highest business value, replaces the most complex sheet)
4. D4 (no backend deps — can be parallelised with any other phase)
5. B4 → D5 (requires new model, most backend work)

---

## Frontend Stack

| Concern | Choice |
|---|---|
| Framework | React 19 + Vite 6.x + TypeScript 5.x |
| Styling | Tailwind CSS v4 + Shadcn UI + Lucide React |
| Server state | TanStack Query v5 |
| Local UI state | Zustand |
| Forms | React Hook Form + Zod |
| Testing | Vitest + React Testing Library + MSW |
| Package manager | npm |

**Architecture rules (hard — never violate):**
- API calls live only in `src/hooks/api/use<Domain>.ts` — components never fetch directly
- `src/features/<domain>/` for all module-specific components and hooks
- `any` type is banned
- All API shapes have explicit TypeScript interfaces matching DRF serializers
- Forms use React Hook Form + Zod mirroring backend validation

**Validation gate (must pass before every commit):**
```bash
npm run test        # Vitest
npm run type-check  # tsc
npm run lint        # ESLint
```

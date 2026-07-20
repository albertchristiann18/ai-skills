---
paths:
  - "mini-erp-backend/**"
---

# Backend structure & conventions (mini-erp-backend/)

Django 5.2 + DRF 3.16 · PostgreSQL 15 (Docker, port 5433) · Python 3.12 · **uv** · pytest · mypy · ruff

## Commands

**Invocation:** run from the workspace root and prefix each command below with `uv run --directory mini-erp-backend` — never `cd` in. See `shell-and-git.md` (the single source of truth for sub-repo command access).

```bash
pytest                                  # all tests — NEVER python manage.py test
pytest apps/<app> -k <name> -v          # single test
mypy --config-file mypy.ini
ruff check && ruff format --check
python manage.py makemigrations <app> && python manage.py migrate
```

**All Python runs through `uv run`** — never bare `python3`/`python`/`pip` (not auto-approved and bypasses the uv-managed venv). Ad-hoc scripts too: `uv run python -c "…"`.

## Architecture — strict dependency direction

`View (thin) → Serializer (validation) → Service (ALL business logic) → Model (fields/constraints only)`

| Layer | Location | Rule |
|---|---|---|
| View | `<app>/views.py` | Parse request, permission check, call service, return response — no business logic, no ORM beyond permission lookups |
| Serializer | `<app>/serializers.py` | Input validation, field formatting |
| Service | `<app>/services/<domain>_service.py` | All business logic; `@transaction.atomic` on every 2+-table mutation; `select_for_update()` on stock/financial rows; never accepts `request` objects |
| Model | `<app>/models.py` | Fields, constraints, properties, `__str__` only; all extend `DefaultModel` (ULID id + company FK + cdate/udate) |

Every app: `factories.py, models.py, serializers.py, services/, tests.py, urls.py, views.py`

## Domain map

`catalog` (products/variants) · `inventory` (multi-warehouse stock, FIFO COGS via `ProductCogs` layers, `StockMovement` audit; `available_qty = max(0, physical_qty - checkout_qty)`) · `purchasing` (PO `DRAFT→ORDERED→SHIPPED→DELIVERED→COMPLETED`; ORDERED creates AP + incoming StockMovement, DELIVERED creates FIFO layers) · `sales` (SO `PENDING→CONFIRMED→SHIPPING→DELIVERED→COMPLETED→RETURNED`; CONFIRMED deducts stock + consumes FIFO, COMPLETED creates AR; returns = LIFO-order FIFO reversal) · `finance` (AP/AR, over-payment guard) · `marketplace` (Shopee/TikTok sync — `apps/marketplace/{shopee,tiktok}` subpackages, app labels `shopee`/`tiktok`; fire-and-forget try/except, must NEVER break internal transactions; ERP is source of truth; inline imports to avoid circular deps) · `core/` (`DefaultModel`, `Company`, permissions, `generate_ulid`)

## Style

- Double quotes · 100-char lines · full modern type hints (`dict[str, Any]`, `X | None` — never `Optional`/`Dict`/`List`) · mypy passes with no ignores
- No dead code, commented-out code, unused imports, TODO stubs, magic strings

## Efficiency (hard requirements)

- No ORM calls inside Python loops — `select_related`/`prefetch_related` or one queryset outside the loop
- No `create()`/`.save()` in loops — `bulk_create`/`bulk_update`
- Aggregate/annotate in SQL, not Python loops; never execute the same queryset twice in one function

## Tests

- factory-boy factories only (never `Model.objects.create()` for test data); test services directly; mock all external APIs
- Names describe business scenarios: `test_fifo_cost_assignment_uses_oldest_batch_first`, not `test_calculate`
- Cover: happy path, business rules, edge cases (zero qty, max, duplicates, decimal precision), failure paths

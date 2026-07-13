# Tickets: Backend App Restructure — BE5 (narrow inventory to four models)

BE5 of the App Restructure Refactor. Source spec: `.claude/scratch/backend-refactor/PRD-BE5.md`
(wayfinder effort `.claude/scratch/backend-refactor/`, issue 03). Pure-structural: no behavior change,
no API-URL change, table names unchanged, **test count must not change** (record
`uv run pytest --collect-only -q | tail -1` baseline before starting). Both tickets are state-only
Python + Django moves via the `noop_fk_refs` / `SeparateDatabaseAndState` pattern (prior art
BE2/BE3/BE4) — every new migration emits **zero DDL** (`sqlmigrate` proves it).

Work the **frontier**: any ticket whose blockers are all done. (BE4b — marketplace cluster —
committed at `7e54384`.) One ticket = one repo = one fresh session; clear context between tickets.

## BE5a — Relocate `ProductDimensionImage` `inventory` → `catalog` ✅ DONE (backend 693fe27)

**Repo:** backend

**What to build:** `ProductDimensionImage` (per-dimension product media, sibling of `ProductPhoto`)
becomes owned by `catalog`, alongside its factory. From the outside nothing changes: the
`POST`/`DELETE /product/{id}/dimension-image/` endpoint keeps its exact URL, parsers, fields, and
200/204/400/404 semantics; the `inventory_productdimensionimage` table keeps its exact physical
name; every FK constraint is left physically in place. The endpoint action and `ProductService`
dimension-image methods already live in `catalog` and only reach into `inventory` via inline imports
— those switch to the catalog model. This is a Python + Django app-state move only; it lands
atomically (any partial state leaves the suite red). Mirrors BE1's `ProductPhoto`→catalog move.

**Blocked by:** None — can start immediately. (BE4b already committed.)

- [ ] `ProductDimensionImage` defined in `apps/catalog/models.py`, fields/`db_column`/`related_name`/
      `unique_together` byte-identical, `product` FK now an intra-`catalog` FK to `catalog.Product`,
      with `db_table` pinned to its **verified** current physical name (re-confirm against
      `information_schema.tables` before pinning — do not trust Django's default). Base class
      `DefaultModel` imported from `core`.
- [ ] `ProductDimensionImageFactory` moved from `apps/inventory/factories.py` into
      `apps/catalog/factories.py`; the `ProductDimensionImage` import removed from inventory factories.
- [ ] `apps/catalog/services/product_service.py` `upsert_dimension_image` / `delete_dimension_image`
      reference the catalog model (inline `from apps.inventory.models import ProductDimensionImage`
      replaced with a catalog reference; signatures and behavior unchanged). The
      `manage_dimension_image` viewset action logic is untouched.
- [ ] State-only migrations, **zero DDL**: a `catalog` `CreateModel(ProductDimensionImage)`
      (`database_operations=[]`, `db_table` pinned) + an `inventory` `DeleteModel(ProductDimensionImage)`
      that depends on the catalog CreateModel. `sqlmigrate` on both emits no DDL.
- [ ] `DimensionImageAPITest` (in `apps/catalog/tests.py`) assertions preserved **unchanged**
      (net-zero); its `ProductDimensionImage` / `ProductDimensionImageFactory` imports now source from
      catalog. The single `ProductDimensionImageFactory` usage in `apps/inventory/tests.py` updated to
      import from catalog, assertion unchanged.
- [ ] `MigrationGraphOrderingRegressionTests` (existing class in `catalog/tests.py`) extended with the
      edge proving `catalog`'s `CreateModel` is ordered before `inventory`'s `DeleteModel` and that
      pre-delete project state renders without lazy-reference errors — reuse the existing structural
      pattern, do not invent a new one.
- [ ] `grep -rn "apps.inventory.models import ProductDimensionImage" mini-erp-backend/apps` (excluding
      `/migrations/`) → **zero hits**.
- [ ] `makemigrations --check --dry-run` clean; `migrate --plan` no `CircularDependencyError`;
      `pytest --collect-only` count == baseline + any new regression tests; `pytest --create-db` green
      from a fresh test DB; a rollback/reapply drill on the dev DB keeps the media table + all FK
      constraints intact throughout; mypy + ruff clean.

## BE5b — Retire the `inventory.ProductVariant` proxy shim ✅ DONE (backend 746286a)

**Repo:** backend

**What to build:** The `class ProductVariant(CatalogProductVariant): proxy = True` compatibility shim
in `apps/inventory/models.py` is deleted, and the three inventory stock FKs that pointed at it
(`ProductVariantWarehouse.product_variant`, `ProductCogs.product_variant`,
`StockMovement.product_variant`) point at the concrete `catalog.ProductVariant` instead. From the
outside nothing changes: identical DB columns, identical target table, zero DDL; all stock/COGS/
movement behavior (FIFO cost assignment, stock deduction, movement audit) is byte-identical. No
external module imports the proxy (verified) — only inventory's own FKs and historical migrations
reference it, so blast radius is inventory's `models.py` plus migration wiring. State-only move;
lands atomically. After this ticket `apps/inventory/models.py` defines exactly `Warehouse`,
`ProductVariantWarehouse`, `ProductCogs`, `StockMovement` — the BE3→BE4→BE5 narrowing is complete.

**Blocked by:** BE5a — serializes new-migration creation on the `inventory` app (no migration-number
race) and keeps one migration graph being traced at a time.

- [ ] The `ProductVariant` proxy class removed from `apps/inventory/models.py`; the
      `ProductVariant as CatalogProductVariant` import alias replaced with a concrete
      `from apps.catalog.models import ProductVariant` used as the FK target.
- [ ] The three FK fields retargeted from the local proxy to `catalog.ProductVariant`; `db_column`,
      `on_delete`, `related_name`, and `unique_together`/index definitions unchanged.
- [ ] State-only migrations, **zero DDL**: an `inventory` `AlterField` retargeting the three
      `product_variant` FKs `inventory.ProductVariant` → `catalog.ProductVariant`, plus a state-only
      `DeleteModel(ProductVariant)` for the proxy. `sqlmigrate` emits no DDL; old migrations that
      reference `inventory.productvariant` still resolve in both forward and backward plans.
- [ ] `MigrationGraphOrderingRegressionTests` extended with the edge(s) proving the FK-retarget
      migration is ordered correctly relative to the proxy `DeleteModel` and any `catalog.ProductVariant`
      lazy references render without error.
- [ ] Existing `inventory`, `purchasing`, and `sales` stock/COGS/movement suites stay green with **no
      assertion changes** — proving the retarget is behavior-neutral.
- [ ] `grep -rn "inventory.ProductVariant" mini-erp-backend/apps` (excluding `/migrations/`) →
      **zero hits**; `apps/inventory/models.py` defines exactly Warehouse / ProductVariantWarehouse /
      ProductCogs / StockMovement.
- [ ] `makemigrations --check --dry-run` clean; `migrate --plan` no `CircularDependencyError`;
      `pytest --collect-only` count == prior baseline + any new regression tests; `pytest --create-db`
      green from a fresh test DB; a rollback/reapply drill on the dev DB keeps all four inventory
      tables + the stock/COGS/movement FK constraints intact throughout; mypy + ruff clean.

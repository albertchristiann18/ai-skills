# Tickets: Backend App Restructure — BE8 (split `apps/inventory` tests into a `tests/` package)

BE8 of the App Restructure Refactor. Source spec: `scratch/backend-refactor/PRD-BE8.md`
(wayfinder effort `scratch/backend-refactor/`, issue 06). **Pure reorganization — NOT a
functional change:** no test is added, removed, renamed, or changed in behavior; no production code,
model, serializer, service, migration, or API URL changes. The collected test count **must not
change**. Frontier: BE3–BE7 are committed, so BE8 was unblocked and ready.

One atomic ticket — the whole inventory split is a single vertical unit (no partial-split value).
One ticket = one repo (backend) = one fresh session.

Status: done (backend b67fb45)

## BE8 — Split `apps/inventory/tests.py` into `apps/inventory/tests/` package

**Repo:** backend

**Blocked by:** None — BE3 ✅ BE4 ✅ BE5 ✅ BE6 ✅ BE7 ✅ (`1a0fa88`) all committed.

**What to build:** Reorganize inventory's flat `tests.py` (2,524 lines, 82 collected tests, 11 classes)
into a `tests/` package split by the layer each test exercises, move factories into the package, and
repoint every cross-app import of inventory factories — with the suite collecting the exact same 82
inventory tests (748 full) and staying fully green.

- [x] `apps/inventory/tests/` package created with `__init__.py`; classes routed by layer into
      `test_services.py` (4 service/edge classes) and `test_views.py` (7 `APITestCase` classes).
      No `test_models.py`/`test_serializers.py`/`test_migrations.py` — none cleanly separable, omitted
      rather than left empty. Class + method names preserved verbatim.
- [x] `apps/inventory/factories.py` → `apps/inventory/tests/factories.py` (no internal string
      self-reference to repoint).
- [x] All 6 cross-app imports of `apps.inventory.factories` repointed to `apps.inventory.tests.factories`
      (`finance`, `marketplace/shopee`, `marketplace/tiktok`, `purchasing`, `sales`, `core`).
- [x] Old `apps/inventory/tests.py` deleted (no re-export shim).
- [x] **Invariant:** `pytest apps/inventory --collect-only -q` == `82 tests collected` after the split;
      full-suite `--collect-only` total unchanged at 748.
- [x] `uv run --directory mini-erp-backend pytest` fully green (748 passed, incl. every repointed app).
- [x] mypy clean (`--config-file mypy.ini`), ruff check + format clean, no new ignores.

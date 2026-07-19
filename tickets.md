# Tickets: Backend App Restructure — BE7 (split `apps/catalog` tests into a `tests/` package)

BE7 of the App Restructure Refactor. Source spec: `scratch/backend-refactor/PRD-BE7.md`
(wayfinder effort `scratch/backend-refactor/`, issue 05). **Pure reorganization — NOT a
functional change:** no test is added, removed, renamed, or changed in behavior; no production code,
model, serializer, service, migration, or API URL changes. The collected test count **must not
change**. Frontier: BE3–BE6 are committed, so BE7 is unblocked and ready.

One atomic ticket — the whole catalog split is a single vertical unit (no partial-split value).
One ticket = one repo (backend) = one fresh session.

Status: done (backend 1a0fa88)

## BE7 — Split `apps/catalog/tests.py` into `apps/catalog/tests/` package

**Repo:** backend

**Blocked by:** None — BE3 ✅ BE4 ✅ BE5 ✅ BE6 ✅ (`72ef382`) all committed.

**What to build:** Reorganize catalog's flat `tests.py` (1,685 lines, 123 collected tests, 19 classes)
into a `tests/` package split by the layer each test exercises, move factories into the package, and
repoint every cross-app import of catalog factories — with the suite collecting the exact same 123
catalog tests and staying fully green.

- [x] `apps/catalog/tests/` package created with `__init__.py`; classes routed by layer into
      `test_views.py`, `test_services.py`, `test_models.py`, and `test_migrations.py`
      (`DatabaseSchemaRegressionTests` + `MigrationGraphOrderingRegressionTests` land here, not in
      `test_models.py`); `test_serializers.py` created only if serializer-focused tests separate
      cleanly (omit rather than leave empty). Class + method names preserved verbatim.
- [x] `apps/catalog/factories.py` → `apps/catalog/tests/factories.py`; internal
      `factory.SubFactory("apps.catalog.factories.CategoryFactory")` string updated to the new path.
- [x] All 16 cross-app imports of `apps.catalog.factories` repointed to `apps.catalog.tests.factories`
      (`sales`, `purchasing`, `inventory`, `finance`, `marketplace`, `marketplace/shopee`,
      `marketplace/tiktok`, `core` — both root `factories.py` modules and test files).
- [x] Old `apps/catalog/tests.py` deleted (no re-export shim).
- [x] **Invariant:** `uv run --directory mini-erp-backend pytest apps/catalog --collect-only -q | tail -1`
      == `123 tests collected` after the split; full-suite `--collect-only` total unchanged vs baseline.
- [x] `uv run --directory mini-erp-backend pytest` fully green (incl. every repointed app).
- [x] mypy clean (`--config-file mypy.ini`), ruff check + format clean, no new ignores.

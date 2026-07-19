# Tickets: Backend App Restructure — BE9 (split `apps/purchasing` tests into a `tests/` package)

BE9 of the App Restructure Refactor. Source spec: `scratch/backend-refactor/PRD-BE9.md`
(wayfinder effort `scratch/backend-refactor/`, issue 05). **Pure reorganization — NOT a
functional change:** no test is added, removed, renamed, or changed in behavior; no production code,
model, serializer, service, migration, or API URL changes. The collected test count **must not
change**. Frontier: BE3–BE8 are committed, so BE9 is unblocked and ready. This is the **largest and
highest-risk split** in the pass (29 classes, 273 tests) — the plan flags it "do carefully."

One atomic ticket — the whole purchasing split is a single vertical unit (no partial-split value;
any mid-split state breaks the count invariant). One ticket = one repo (backend) = one fresh session.

Status: done (backend d67f281)

## BE9 — Split `apps/purchasing/tests.py` into `apps/purchasing/tests/` package

**Repo:** backend

**Blocked by:** None — BE3 ✅ BE4 ✅ BE5 ✅ BE6 ✅ BE7 ✅ BE8 ✅ (`b67fb45`) all committed.

**What to build:** Reorganize purchasing's flat `tests.py` (6,307 lines, 273 collected tests,
29 classes — the largest test file in the repo) into a `tests/` package split by the layer each test
exercises, move factories into the package, and repoint every cross-app import of purchasing factories
— with the suite collecting the exact same 273 purchasing tests (748 full) and staying fully green.
Route the 29 classes deliberately and re-measure the collected count after each class-group so a
dropped class is caught immediately, not at the end.

- [x] `apps/purchasing/tests/` package created with `__init__.py`; the 29 classes routed by layer:
      `test_migrations.py` (`MigrationGraphOrderingRegressionTests` — its own module, per BE7),
      `test_serializers.py` (`PurchaseOrderSerializerValidationTest`, `POListSerializerExpansionTest`,
      `PurchaseOrderDetailSerializerProductFieldsTest`), `test_views.py` (the endpoint/`APITestCase`
      classes), `test_services.py` (PO service, stateless sourcing, forecasting/CBM/freight,
      exchange-rate, import, per-company numbering, edge cases). `test_models.py` only if a class
      cleanly belongs — omit rather than leave empty. Class + method names preserved verbatim; only
      the file portion of each node ID changes. Bucketing is a judgment call — read each class.
- [x] `apps/purchasing/factories.py` → `apps/purchasing/tests/factories.py` (its `SubFactory` calls
      use imported symbols — no internal string self-reference to repoint).
- [x] All 7 cross-app imports of `apps.purchasing.factories` repointed to
      `apps.purchasing.tests.factories` (re-grep live at build time): `apps/catalog/tests/test_views.py`,
      `apps/marketplace/shopee/tests.py`, `apps/inventory/tests/test_services.py`,
      `apps/inventory/tests/test_views.py`, `apps/finance/factories.py`, `apps/finance/tests.py`,
      `core/tests.py`. Note `apps/finance/factories.py` is a **non-test** file that chains through
      purchasing factories — repoint it too (this repoint travels unchanged into BE11).
- [x] Old `apps/purchasing/tests.py` deleted (no re-export shim).
- [x] **Invariant:** `pytest apps/purchasing --collect-only -q` == `273 tests collected` after the
      split; full-suite `--collect-only` total unchanged at `748`. Re-measure after each class-group.
- [x] `uv run --directory mini-erp-backend pytest` fully green (748 passed, incl. every repointed app).
- [x] mypy clean (`--config-file mypy.ini`), ruff check + format clean, no new ignores.

---
name: tdd-mini-erp
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle — consult them before and during the loop, not after.

When exploring the codebase, read `CONTEXT.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification — "user can checkout with valid cart" tells you exactly what capability exists — and survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.

## Seams — where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** Before writing any test, write down the seams under test and confirm them with the user. No test is written at an unconfirmed seam. You can't test everything — agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.

Ask: "What's the public interface, and which seams should we test?"

## Anti-patterns

- **Implementation-coupled** — mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological** — the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth — a known-good literal, a worked example, the spec.
- **Horizontal slicing** — writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead — one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** It belongs to the review stage (see the `code-review` skill), not the red → green implementation cycle.

## Project commands (this two-repo workspace)

One ticket targets one repo. Run the loop's commands from the workspace root via the directory flag, never by `cd`-ing in (see `shell-and-git.md`): prefix backend commands with `uv run --directory mini-erp-backend`, frontend with `npm run … --prefix mini-erp-frontend`. Single files during red-green; the full suite once at the end (the `/orchestrate-ticket` gate re-runs it before commit).

**Backend — `mini-erp-backend/` (Django + uv):**
- Single test: `pytest apps/<app> -k <name> -v`
- Full suite: `pytest` (never `python manage.py test`)
- Types: `mypy --config-file mypy.ini` · Lint: `ruff check && ruff format --check`
- **Seam = the service/selector layer** (HackSoft): test `services.py`/`selectors.py`, plus one thin integration test per endpoint — not ORM internals or views.
- Factories over fixtures (factory_boy per app). Money/quantities are `Decimal` in code and in assertions.

**Frontend — `mini-erp-frontend/` (React + Vite + Vitest):**
- Single test: `npm run test -- pages/<domain>/__tests__/<file>.test.tsx`
- Validation gate: `npm run test && npm run type-check && npm run lint`
- **Seam = the component's public props / the query hook** — test behaviour a user observes (Vitest + RTL + MSW), not internal state.

# AGENTS.md (spilli-dbal)

## Overview
- Web-framework-independent CRUD library on SQLAlchemy 2.0 + Marshmallow 4.0. Package: `src/spilli_dbal/` (`spilli_dbal*`).
- Python >= 3.12 (CI/tox: 3.12–3.15). Exports (`spilli_dbal.__init__`): `ModelMixin`, `UTCDateTime`, `SqlaDBAL`, `AsyncSqlaDBAL`, `StatementMaker`, `SpilliDBALError`.

## Architecture
- `models/`: `ModelMixin` adds UUID `id` (`uuid4()` default), `created_at`/`updated_at`. `UTCDateTime` requires tz-aware UTC on bind and coerces naive DB values to UTC.
- `dbal/sqla.py` + `dbal/async_sqla.py`: generic DBALs (`SqlaDBAL[M]`, `AsyncSqlaDBAL[M]`) resolve model from typed subclass (`__orig_bases__`); subclassing without a concrete model type fails.
  - `create()` commits. `update()`/`delete()` rollback on handled errors but do not commit (caller commits).
  - `bulk_create()` executes insert without commit and returns SQLAlchemy `Result`. `bulk_update()` executes `update(model), data`.
  - Reads use `select(model)` + scalars. `read_filtered_list()` supports list values as `IN` and optional `sort_field`/`sort_order`. `delete()`/`bulk_delete()` execute directly.
  - DB errors are mapped via `dbal/exceptions.py` (SQLite/Postgres cases handled).
- `statement_maker.py`: builds/validates SQL JSON (`SQLJSONSchema`/Marshmallow).
  - `__init__(..., stmt: Select | None = None)`: if `stmt` is provided, first `stmt.column_descriptions` entity must be `self._model` (`ValueError` otherwise).
  - `make_stmt()` uses base `stmt` (or `select(model)`), then applies `where`, `order_by`, `limit`, `offset`.
  - `make_where()` accepts only one top-level key: `and` (`or` -> `NotImplementedError`). Operators: `lt/le/eq/ne/ge/gt/in/ilike` (`ilike` wraps `%value%`).
- `dbal/paginate.py`: `PageMixin`/`AsyncPageMixin` parse prefixed params (`lt/le/eq/ne/ge/gt/in`, `contain__*` -> `ilike`, `sort__field=asc|desc`) into `{'and': [...]}` + `order_by`.
  - `paginate(..., stmt=None, include_metadata=False, **params)` passes `stmt` to `StatementMaker`.
  - Metadata total uses `select(func.count()).select_from(statement.order_by(None).limit(None).offset(None).subquery())` (preserves joins/filters from base stmt).
- `schemas/base.py`: `BaseSchema` drops empty values on dump (except `skipped_keys`) and enforces UTC datetime fields.

## Workflow
- After every change, run `make format` (only lint/autoformat command; pre-commit on all files).
- Before committing, run `make test`.

## Dev commands (Makefile)
- `make venv` — create `.venv` (`python3.12`) and install editable `.[dev]`.
- `make format` — `pre-commit run -a`.
- `make test` — `pytest -x --cov-report term-missing:skip-covered --cov=src/ tests/`.
- `make tox` — tox in parallel (`py315,py314,py313,py312`).
- `make build` / `make install` / `make all` (`install` + `tox`).

## Tests
- `tests/conftest.py`: in-memory SQLite fixtures (`PRAGMA foreign_keys=ON`), models `Parents/Children/Fathers` (`ModelMixin` + declarative base), sync/async engines/sessions, DBAL fixtures/helpers.
- Coverage areas: `tests/dbal/test_dbal.py` (sync+async CRUD paths), `tests/dbal/test_dbal_error.py`, `tests/test_pagination_mixin.py`, `tests/test_statement_maker.py`, `tests/test_model_mixin.py`, `tests/test_dbal_typing.py`.

## Tooling / CI
- Pre-commit: pyupgrade (py312+), black (line 100), reorder-python-imports, flake8 (+bugbear/implicit-str-concat/pytest), bandit, docformatter/docsig/pycln, etc. Config: `.pre-commit-config.yaml`, `pyproject.toml`.
- CI (`.github/workflows/testing.yaml`, on push): `linters` (`make format`), `test`, `tox`, `build` on Python 3.12–3.15.

## Gotchas
- DBAL must be subclassed as `SqlaDBAL[Model]` / `AsyncSqlaDBAL[Model]`.
- `StatementMaker`/`paginate(stmt=...)`: base stmt's first entity must match the DBAL model; custom joined stmt is supported and preserved in pagination count.
- Only top-level `and` is supported in where JSON; `PageMixin` always builds `{'and': [...]}`.
- `contain__*` uses `ilike '%value%'`; `sort__field` accepts only `asc`/`desc`.
- `UTCDateTime` rejects naive/non-UTC datetimes; naive result values are normalized to UTC.
- `bulk_create()` does not commit and returns `Result`; `create()` commits; `update()`/`delete()` do not commit.

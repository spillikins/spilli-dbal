## Version 2.1.0

* Add optional base SQLAlchemy `Select` (`stmt`) support to `StatementMaker`, with validation
  that the statement's first entity matches the DBAL model.
* Add optional `stmt` support to `PageMixin.paginate()` and `AsyncPageMixin.paginate()` for
  custom or joined base queries.
* Preserve joins and filters from custom base statements when calculating pagination
  totals (`include_metadata=True`).

## Version 2.0.0

* Add async support.

## Version 1.1.1

* Remove dead code.
* Fix tests.

## Version 1.1.0

* Add `UTCDateTime` field.
* Remove dead code.

## Version 1.0.0

* Moved from the db-first project.

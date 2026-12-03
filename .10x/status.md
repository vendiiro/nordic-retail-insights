# Status

2026-12-03: Repo created. Task 1 (data foundation) implemented: UCI download + conversion with
manifest, synthetic offline sample, DuckDB data-quality profile, 9 tests, CI on Ubuntu and Windows.
Not yet run against the real UCI file (cloud environment cannot reach archive.ics.uci.edu); the
owner's first `uv run download-data` fills in `docs/data-source.md`.
Next: task 2 (dbt staging + star schema).

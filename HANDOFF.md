# Handoff

Latest first. Each entry lets another agent or person continue without the chat.

## 2026-12-03 — Task 1: data foundation

- Repo: `vendiiro/nordic-retail-insights` (created by the owner 2026-12-03; decision card chose
  "new public repo, open data"). `main` holds an initial commit; task 1 is on branch
  `task-1-data-foundation` with its PR (see PR list).
- Done: `download-data` (UCI zip -> one CSV + manifest with SHA-256), `make-sample` and `demo`
  (seeded synthetic sample, offline), `profile-data` (DuckDB data-quality profile), 9 pytest
  tests, ruff clean, CI matrix Ubuntu + Windows (pwsh).
- Tested: pytest, ruff check/format, `uv run --offline demo` in the cloud (Linux). Windows via CI.
- Not tested: download of the real UCI file (cloud network blocks archive.ics.uci.edu). The owner
  runs `uv run download-data` and `uv run profile-data` in `C:\dev\nordic-retail-insights` and the
  figures go into `docs/data-source.md`.
- Open decisions: none blocking. Later: Publish to web in the LUT tenant (fallback screenshots/PDF/video).
- Next: task 2, dbt staging + star schema (see `docs/PLAN.md`).
- Plan doc: https://claude.ai/artifact/KmScCDa3Uj736Dnpsg7WZq

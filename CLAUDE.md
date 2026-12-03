# CLAUDE.md — Nordic Retail Insights

Rules for any contributor or agent. Read this, then `docs/PLAN.md`, `.10x/status.md`,
`HANDOFF.md`, `.10x/specs/` and `.10x/adrs/`. Everything needed to continue is in the repo.

## What this repo is
Executive Power BI analytics + EDA + ML/ANN on UCI Online Retail II (CC BY 4.0).
Sister project of `vendiiro/nordic-data-platform` (CRM, energy, ERP); same stack and rules.
Educational and portfolio use only. Nothing here is business, financial or investment advice.

## Working rules
1. **Plan before code.** Every feature has a short spec in `.10x/specs/`; structural changes need an ADR in `.10x/adrs/`.
2. **Small tasks.** One task from `docs/PLAN.md` at a time (half a day or less), one PR each, with tests.
3. **Honest evaluation.** Time-based splits only, no look-ahead, compare every model (MLP included) with a simple baseline, report negative results, state limits.
4. **Data.** Never commit the UCI file or derived full-size data (`data/raw/` is git-ignored). The offline sample is synthetic and seeded.
5. **Secrets.** None are needed. If one ever is, it lives only in `.env` (git-ignored).
6. **Every number is computed in SQL or Python and covered by a test.** DAX measures are documented in `docs/powerbi/measures.md` and checked against SQL.
7. **Demo mode works offline.** `uv run demo` needs no account and no network.
8. **Windows first.** Commands in docs work in PowerShell 7. Use `uv`, `duckdb`/`dbt-duckdb`, `pytest`, `ruff`.
9. **Ask with multiple choice** (2-4 options, one recommended) only when the owner's input is needed. Never ask for tokens or passwords.
10. **No Python visuals in Power BI** (Publish to web does not support them); models write result tables.

## Wording
Use "model estimate", "screen results", "candidates". Avoid "recommend", "will" (as a prediction) and "guaranteed" in results.

## Definition of done (per task)
Tests pass, `ruff check` and `ruff format --check` clean, docs updated, `.10x/status.md` and `HANDOFF.md` updated, commit says what and why.

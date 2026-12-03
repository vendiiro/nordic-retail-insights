# ADR-001: Separate public repo on UCI Online Retail II

Status: Accepted (owner, 2026-12-03, decision card)

## Context
The owner wants executive-level Power BI analyses that combine SQL, EDA, ML and neural networks,
using open sample data. `nordic-data-platform` is private, uses synthetic CRM/ERP data and has its
own cloud/Power BI plan in progress.

## Decision
Start `vendiiro/nordic-retail-insights` as a separate, public repo on UCI Online Retail II
(CC BY 4.0, ~1.07M transaction lines, direct download without an account). Reuse the stack and
rules of `nordic-data-platform` (uv, DuckDB/dbt-duckdb, PBIP as code, pytest, ruff, Windows CI).

## Alternatives
- New `src/retail` in `nordic-data-platform`: one place, but private and already large.
- Olist Brazilian e-commerce (Kaggle): richer (delivery, reviews) but CC BY-NC-SA and needs a Kaggle account. Kept as a fallback.
- Only deepen existing synthetic data: overlaps the ERP plan, no real data.

## Consequences
Real, messy data shows data-quality work. The raw file is never committed; a synthetic sample keeps
CI and the demo offline. Results describe one UK retailer in 2009-2011 and do not generalise as such.

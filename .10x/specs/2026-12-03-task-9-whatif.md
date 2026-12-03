# Spec: task 9, what-if page

Status: implemented (task 9 PR).
- Parameter tables (CSV, disconnected): price change -20..+20 %, assumed elasticity 0..-3.0, cancelled value kept 0..100 %.
- Measures: Scenario Net Sales = Net Sales x (1 + dp) x (1 + e x dp); Cancel Scenario Net Sales = Net Sales + Cancelled Value x share.
- Elasticity is an assumption the viewer picks, never estimated from this data; the page says so.
- Reference check: SQL twin at price +5 %, elasticity -1.2, 25 % kept, in `reference_values.json`; test compares formulas and values.
Acceptance: hand-counted reference values on the fixture, DAX text equals the documented formula, parameter tables contain the default values.

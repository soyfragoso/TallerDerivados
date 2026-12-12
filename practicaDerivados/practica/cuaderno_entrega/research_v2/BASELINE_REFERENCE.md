# Baseline temporal reference

Status: PASS

Strategy: Baseline BS (diario, sigma=18%)
Execution: one continuous full-sample execution
Source: official engine snapshot and instrumented copy

## Development
- Dates: 2024-01-02 to 2025-06-24
- Anchor: 2024-01-02 EOD
- Daily changes: 371

## Validation
- Dates: 2025-06-25 to 2025-12-18
- Anchor: 2025-06-24 EOD
- Daily changes: 124

## Continuity
The portfolio was executed once over the full sample.
No portfolio, cash, hedge-position, option-book, or history reset
was performed at the development/validation boundary.

## Cost reconciliation
- Full-sample costs: 37637.8938057057
- Development costs: 32773.8847389644
- Validation costs: 4864.0090667414
- Segment sum: 37637.8938057058

The segment cost sum equals full-sample costs.

These metrics are the frozen temporal baseline reference.
They are not results of the user's candidate strategy.

# VIREMONT V6 — Change log

## Finance engine
- Ledger balance accumulation now uses `Decimal` internally and converts to float only at the UI boundary.
- Transaction reference IDs support recurring-schedule idempotency.
- Added a ledger integrity scan for duplicate transaction IDs/references, invalid amounts, missing wallet references, and negative wallet balances.
- Added immutable goal contribution events while preserving the existing Goals summary row.

## New workspaces
- Financial intelligence: category concentration, month-to-month expense context, and an explicitly illustrative 30-day cash scenario.
- Recurring transactions: weekly/monthly schedules with manual due processing and reference-based duplicate protection.
- Assets & liabilities: manually valued registers and net-worth calculation.
- Reconciliation: compare statement balances with ledger balances and preserve the difference for review.
- Financial snapshots: save dated financial-position snapshots.

## Data safety
- Added worksheets only; existing worksheet headers are unchanged.
- Backup ZIP structural verification is available; automatic restore remains intentionally disabled.
- Recurring processing is manual because Streamlit Community Cloud is not a guaranteed always-on background scheduler.
- Google Sheets remains non-transactional and the process lock cannot coordinate separate app instances.


## V6.1 — Overview period views
- Added Daily, Monthly, Yearly, and Overall overview modes.
- Period selection scopes income, expense, net cashflow, chart, and recent activity.
- Current wallet balance and net worth remain explicitly all-time/current-position metrics.
- Added date/month/year selectors and period-aware cashflow grouping.

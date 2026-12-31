# VIREMONT V5 — Personal Finance Workspace

A responsive personal-finance workspace built with Streamlit, Plotly, and Google Sheets. The V5 release applies a consistent premium navy-and-gold design system, a single branded sidebar, refreshed page layouts, and stronger data-management workflows.

## Included

- Two-stage authentication: Argon2id password verification followed by TOTP.
- Branded sidebar navigation with clear active states and a visible Sign out item.
- Responsive Overview, Transactions, Wallets, Analytics, Budgets, Savings Goals, and Settings pages.
- Ledger-derived wallet balances; expense and transfer operations validate available funds.
- Transaction editing and review-before-void workflow; voided entries remain in the ledger.
- Savings-goal edit/archive and budget edit/archive with audit events.
- Date-filtered analytics, category and wallet spending breakdowns.
- CSV and Excel exports, full workbook JSON snapshot backup, and recent audit activity.
- 20-second worksheet read cache to reduce repeated Google Sheets API calls.

## Local setup

```bash
py -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m auth.setup_auth
streamlit run app.py
```

Copy generated authentication values into `.streamlit/secrets.toml`. Configure `[google]` with your spreadsheet ID and `[google.service_account]` with the service-account credentials. Share the spreadsheet with the service-account email as Editor. Never commit secrets or service-account JSON files.

## Streamlit Community Cloud

Deploy `app.py` from a private GitHub repository and paste the TOML configuration into the app's Secrets settings. Keep `.streamlit/secrets.toml`, `.env`, JSON credentials, and virtual environments out of Git.

## Important data semantics

- Wallet balances are calculated from opening balances and active transaction ledger entries.
- Voiding a transaction preserves its row and excludes it from calculated balances.
- Savings-goal contributions currently update goal progress only. They do not debit a wallet or create a transfer; record a separate transaction if money actually moves.
- Archived goals and budgets remain in Google Sheets for history.
- Wallet names are referenced by transaction rows. Renaming or archiving wallets is intentionally not exposed until a wallet-ID migration is implemented; changing names directly in Sheets can break historical balance attribution.
- Full backup downloads contain private financial records. Store them securely. Restore is not a one-click feature because an unsafe restore can overwrite valid ledger data.

## Reliability and security limitations

Google Sheets is not a transactional database. The write lock protects operations within one Python process only; it does not coordinate multiple app instances or direct edits in Sheets. The 20-second cache is process-local. Five failed logins trigger a five-minute in-process lockout; it resets when the app process restarts. Session expiry is checked on Streamlit reruns. For internet-facing use, keep TOTP enabled and consider an identity-aware access gateway.

Before daily use, test with sample records: income, expense, transfer, transaction edit, transaction void, goal contribution, budget edit/archive, export, and backup. Verify balances against the source ledger and keep periodic backups.

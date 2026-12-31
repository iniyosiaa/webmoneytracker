# VIREMONT Web Finance Dashboard

Personal finance dashboard built with Streamlit and Google Sheets API.

## 1. Local setup

```bash
py -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Create authentication credentials

Run locally:

```bash
python -m auth.setup_auth
```

Copy the generated `[auth]` values into `.streamlit/secrets.toml` locally and into Streamlit Community Cloud > App > Settings > Secrets after deployment. Keep the output private.

## 3. Google Sheets setup

1. Create a NEW Google Spreadsheet.
2. Create a Google Cloud service account and enable Google Sheets API and Google Drive API.
3. Create a service-account JSON key.
4. Share the spreadsheet with the service-account `client_email` as **Editor**. Do not make the spreadsheet public.
5. Copy the spreadsheet ID from its URL.

Create `.streamlit/secrets.toml`:

```toml
[auth]
username = "your-private-username"
password_hash = "paste-argon2-hash-here"
totp_secret = "paste-base32-secret-here"
session_ttl_minutes = 30

[google]
spreadsheet_id = "YOUR_SPREADSHEET_ID"

[google.service_account]
type = "service_account"
project_id = "your-project-id"
private_key_id = "your-private-key-id"
private_key = """-----BEGIN PRIVATE KEY-----
PASTE_PRIVATE_KEY
-----END PRIVATE KEY-----"""
client_email = "your-service-account@your-project.iam.gserviceaccount.com"
client_id = "your-client-id"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "YOUR_CLIENT_CERT_URL"
```

Do not commit this file. `.gitignore` already excludes it.

## 4. Run

```bash
streamlit run app.py
```

On first launch, open Settings and click **Initialize / verify Google Sheets workbook**. The app creates the required worksheets and starter wallet/category rows.

## 5. Deploy to Streamlit Community Cloud

1. Push the project to a private GitHub repository (never include secrets).
2. Create a Streamlit Community Cloud app pointing to `app.py`.
3. Paste the same TOML configuration into the app's Secrets settings.
4. Deploy and verify login, TOTP, and spreadsheet connectivity.

## Security notes

- Authentication uses Argon2id password verification and TOTP second factor.
- Five failed attempts trigger a five-minute in-process lockout. This limiter resets when the app process restarts and is not a substitute for edge/WAF rate limiting.
- Streamlit session state is used for login state and expires after inactivity. It is not a custom hardened identity provider.
- Google Sheets is not a transactional database. The included process-local lock helps prevent overlapping writes within one app process, but does not provide distributed transactions or cross-instance locking.
- Use a dedicated Google service account with access only to this spreadsheet. Rotate its key if exposed.
- For stronger internet-facing protection, put the app behind Cloudflare Access or another identity-aware access gateway. Keep 2FA enabled in VIREMONT too.
- Do not store real financial data until you have tested setup, backup, and recovery with sample data.


## Merged V2 interface and authentication

This build keeps the original finance service and Google Sheets schema, including
transaction editing/voiding, wallet creation, goal contributions, and audit logs.
It applies the refreshed V2 interface, interactive dashboard/analytics charts,
and a two-stage sign-in flow: username/password first, then a six-digit TOTP code.

Keep `.streamlit/secrets.toml` private and do not commit service-account JSON files.


## Google Sheets read-request optimization

The repository now caches worksheet reads in the shared Streamlit resource for
20 seconds. Writes invalidate the affected worksheet cache. Workbook setup is
also performed once per Streamlit process instead of on every app rerun. This
reduces duplicate reads and helps avoid Sheets API HTTP 429 read-per-minute
quota errors. A cold start still performs schema checks; if the Google quota is
already exhausted, wait for the quota window to reset before retrying.


## V4 interface and safety updates
- Uses one native sidebar selector; page modules live in `views/` so Streamlit does not auto-register them as a second navigation menu.
- Login screen hides the Streamlit header/toolbar strip and uses a compact top layout.
- Savings goals support edit and archive. Archive is a soft-delete: the row and audit trail remain in Google Sheets.
- Transaction void requires a review step and explicit confirmation. Voided ledger entries remain stored and are excluded from balances.
- Goal edits cannot lower a target below the amount already saved.
- Repository record parsing pads short rows to the header width to avoid missing-key edge cases.

## Data integrity note
Google Sheets is not a transactional database. The in-process write lock prevents overlapping writes inside one running app process, but it does not coordinate multiple app instances or external spreadsheet edits. For a personal single-user dashboard this reduces accidental conflicts; it is not a multi-user transaction guarantee. Keep a periodic copy of the spreadsheet as a recovery point.

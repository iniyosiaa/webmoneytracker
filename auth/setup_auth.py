"""Run locally: python -m auth.setup_auth. Keep the output private."""
import getpass
import pyotp
from argon2 import PasswordHasher

username = input("Login username: ").strip()
while not username:
    username = input("Username cannot be empty. Try again: ").strip()
password = getpass.getpass("Create a strong password: ")
confirm = getpass.getpass("Confirm password: ")
if password != confirm:
    raise SystemExit("Passwords do not match.")
if len(password) < 14:
    raise SystemExit("Use at least 14 characters.")
secret = pyotp.random_base32()
uri = pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name="VIREMONT")
print("\\nCopy these values into Streamlit Community Cloud > App > Settings > Secrets.")
print("\\n[auth]")
print(f'username = "{username}"')
print(f'password_hash = "{PasswordHasher().hash(password)}"')
print(f'totp_secret = "{secret}"')
print("session_ttl_minutes = 30")
print("\\nAdd the TOTP secret manually to your authenticator app using this provisioning URI:")
print(uri)
print("\\nIMPORTANT: Do not share this output, commit it, or store it in the repository.")

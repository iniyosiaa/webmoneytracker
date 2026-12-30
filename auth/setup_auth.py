"""Generate Argon2id password hash and TOTP secret for Streamlit Secrets."""
import getpass
import secrets
import string
import pyotp
from argon2 import PasswordHasher

def main():
    username = input("VIREMONT username: ").strip()
    if not username:
        raise SystemExit("Username tidak boleh kosong.")
    password = getpass.getpass("Password (minimal 14 karakter): ")
    confirm = getpass.getpass("Ulangi password: ")
    if password != confirm:
        raise SystemExit("Password tidak cocok.")
    if len(password) < 14:
        raise SystemExit("Password minimal 14 karakter.")
    password_hash = PasswordHasher().hash(password)
    secret = pyotp.random_base32()
    uri = pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name="VIREMONT")
    print("\nTambahkan ke Streamlit Secrets:")
    print(f'username = "{username}"')
    print(f'password_hash = "{password_hash}"')
    print(f'totp_secret = "{secret}"')
    print("\nProvisioning URI (jangan dibagikan):")
    print(uri)
    print("\nGoogle Authenticator → + → Enter a setup key → masukkan totp_secret mentah.")

if __name__ == "__main__":
    main()

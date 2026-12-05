
import hashlib
import os
import getpass

password = getpass.getpass(
    "Masukkan password Admin: "
)

if not password:
    raise ValueError("Password tidak boleh kosong.")

salt = os.urandom(16)
iterations = 600000

hasil_hash = hashlib.pbkdf2_hmac(
    "sha256",
    password.encode("utf-8"),
    salt,
    iterations
)

password_hash = (
    f"pbkdf2_sha256${iterations}$"
    f"{salt.hex()}${hasil_hash.hex()}"
)

print("\nHash password Admin:")
print(password_hash)
print("\nSalin hash ke secrets.toml.")

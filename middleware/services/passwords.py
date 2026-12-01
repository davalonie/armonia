import base64
import hashlib
import hmac
import secrets


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1$" + base64.urlsafe_b64encode(salt + derived).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, n, r, p, payload = stored.split("$", 4)
        raw = base64.urlsafe_b64decode(payload.encode())
        salt, expected = raw[:16], raw[16:]
        if algorithm != "scrypt" or len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.scrypt(password.encode(), salt=salt, n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

"""Password hashing (scrypt) and signed tokens, standard library only."""
import base64
import hashlib
import hmac
import json
import os
import time


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), digest)


def _sign(body: str, secret: str) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def create_token(user_id: int, version: int, secret: str, minutes: int = 60) -> str:
    data = {"uid": user_id, "ver": version, "exp": int(time.time()) + minutes * 60}
    body = base64.urlsafe_b64encode(json.dumps(data).encode()).decode()
    return f"{body}.{_sign(body, secret)}"


def read_token(token: str, secret: str):
    """Return the token data, or None if it is invalid or expired."""
    try:
        body, signature = token.split(".")
        if not hmac.compare_digest(signature.encode(), _sign(body, secret).encode()):
            return None
        data = json.loads(base64.urlsafe_b64decode(body))
        return data if data["exp"] > time.time() else None
    except (ValueError, KeyError, TypeError):
        return None

import os
from datetime import datetime, timedelta, timezone
from secrets import token_bytes

import jwt
from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()
dummy_hash = password_hash.hash("Cuckoo dummy credential for unknown accounts")


def create_signing_key() -> bytes:
    configured = os.environ.get("CUCKOO_JWT_SECRET")
    if not configured:
        return token_bytes(32)
    key = configured.encode("utf-8")
    if len(key) < 32:
        raise ValueError("CUCKOO_JWT_SECRET must be at least 32 bytes")
    return key


def encode_token(account_id: str, key: bytes) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": account_id, "iat": now, "exp": now + timedelta(hours=1)},
        key,
        algorithm="HS256",
    )


def decode_token(token: str, key: bytes) -> str:
    claims = jwt.decode(
        token, key, algorithms=["HS256"], options={"require": ["sub", "iat", "exp"]},
    )
    return claims["sub"]

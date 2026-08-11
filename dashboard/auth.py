"""Dashboard authentication utilities."""

from hashlib import pbkdf2_hmac
from hmac import compare_digest
from typing import Optional


_USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin",
    },
    "staff": {
        "password": "staff123",
        "role": "staff",
    },
}


def hash_password(password: str) -> str:
    """Create a secure password hash."""

    if not isinstance(password, str):
        raise TypeError("Password must be a string.")

    salt = b"ai-whatsapp-dashboard"
    hashed = pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100_000,
    )

    return hashed.hex()


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against a stored hash."""

    if not isinstance(password, str):
        return False

    if not isinstance(hashed_password, str):
        return False

    try:
        expected = hash_password(password)
        return compare_digest(expected, hashed_password)
    except (TypeError, ValueError):
        return False


def authenticate_user(
    username: str,
    password: str,
) -> Optional[dict]:
    """Authenticate a dashboard user."""

    if not username or not password:
        return None

    user = _USERS.get(username)

    if user is None:
        return None

    stored_password = user["password"]

    if password != stored_password:
        return None

    return {
        "username": username,
        "role": user["role"],
    }

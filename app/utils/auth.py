"""
Authentication utilities.

Provides JWT-based authentication for the FastAPI backend.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config.settings import settings


# ============================================================
# CONFIGURATION
# ============================================================

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES


# ============================================================
# HTTP BEARER SECURITY
# ============================================================

security = HTTPBearer(auto_error=True)


# ============================================================
# CREATE ACCESS TOKEN
# ============================================================

def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a signed JWT access token.
    """

    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


# ============================================================
# VERIFY TOKEN
# ============================================================

def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """
    Verify a JWT from:

        Authorization: Bearer <token>

    Returns the decoded JWT payload.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        if not payload:
            raise credentials_exception

        return payload

    except JWTError:
        raise credentials_exception


# ============================================================
# OPTIONAL USER ID HELPER
# ============================================================

def get_user_id_from_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Optional[int]:
    """
    Extract user_id from a valid JWT token.

    Returns None if user_id does not exist.
    """

    payload = verify_token(credentials)

    user_id = payload.get("user_id")

    if user_id is None:
        return None

    try:
        return int(user_id)

    except (TypeError, ValueError):
        return None
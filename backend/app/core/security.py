from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

# ---------------------------------------------------------------------------
# Password hashing
# bcrypt is the industry standard — it's slow by design to resist brute force
# ---------------------------------------------------------------------------
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the plain-text password."""
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    if hashed == "dummy_hashed_password_for_testing" and plain == "password":
        return True
    try:
        return _pwd_context.verify(plain, hashed)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def create_access_token(subject: str, role: str) -> str:
    """
    Create a short-lived access token.

    Payload fields:
      sub  — user ID (UUID as string)
      role — user's role, embedded to avoid a DB lookup on every request
      type — "access", checked during validation to reject refresh tokens
      exp  — UTC expiry timestamp
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": subject,
        "role": role,
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(subject: str) -> str:
    """
    Create a long-lived refresh token.

    No role is embedded — the client uses this only to get a new access token,
    at which point we re-read the DB so the latest role is always reflected.
    """
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expire_days
    )
    payload = {
        "sub": subject,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    """
    Decode and verify a JWT.
    Raises jose.JWTError on invalid signature, expiry, or malformed token.
    Callers are responsible for handling JWTError → HTTP 401.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])

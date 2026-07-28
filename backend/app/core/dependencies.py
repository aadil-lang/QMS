from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User

# ---------------------------------------------------------------------------
# OAuth2 scheme
# tokenUrl tells Swagger where to send the login form — used only for the
# "Authorize" button in the Swagger UI, not for actual auth logic.
# ---------------------------------------------------------------------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/swagger-login")


# ---------------------------------------------------------------------------
# get_current_user
# ---------------------------------------------------------------------------
async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Dependency: decode the Bearer token and return the authenticated User.

    Raises HTTP 401 if:
      - Token is missing, malformed, or expired
      - Token type is not "access" (rejects refresh tokens used as access tokens)
      - User no longer exists or is deactivated
    """
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token(token)
    except JWTError:
        raise unauthorized

    # Reject refresh tokens presented as access tokens
    if payload.get("type") != "access":
        raise unauthorized

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise unauthorized

    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise unauthorized

    return user


# ---------------------------------------------------------------------------
# require_role  — role-based access control factory
# ---------------------------------------------------------------------------
def require_role(*roles: str):
    """
    Return a FastAPI dependency that enforces one of the given roles.

    Usage:
        @router.post("/approve")
        async def approve(user = Depends(require_role("quality_manager"))):
            ...

        # Multiple allowed roles:
        async def create(user = Depends(require_role("quality_manager", "investigator"))):
            ...
    """
    async def _check(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Role '{current_user.role}' is not permitted. "
                    f"Required: {list(roles)}"
                ),
            )
        return current_user

    return _check


# ---------------------------------------------------------------------------
# Typed aliases — keep route signatures clean
# ---------------------------------------------------------------------------
CurrentUser = Annotated[User, Depends(get_current_user)]
QualityManager = Annotated[User, Depends(require_role("quality_manager"))]
Investigator = Annotated[User, Depends(require_role("quality_manager", "investigator"))]

# Code Review — Tasks 1 & 2

### docker-compose.yml

`$lang
version: '3.9'

services:

  # PostgreSQL
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_USER: pharma_user
      POSTGRES_PASSWORD: pharma_pass
      POSTGRES_DB: pharma_qms
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U pharma_user -d pharma_qms"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Backend (FastAPI)
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "8000:8000"
    env_file:
      - ./backend/.env
    volumes:
      - ./backend:/app
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  postgres_data:

``n
### backend\requirements.txt

`$lang
# Web Framework
fastapi==0.115.5
uvicorn[standard]==0.32.1

# Database
sqlalchemy==2.0.36
asyncpg==0.30.0           # async PostgreSQL driver
alembic==1.14.0           # migrations (wired up in next task)

# Settings
pydantic==2.10.3
pydantic-settings==2.6.1
python-dotenv==1.0.1

# Auth
python-jose[cryptography]==3.3.0   # JWT encode / decode
passlib[bcrypt]==1.7.4             # password hashing
email-validator==2.2.0             # validates EmailStr in Pydantic

``n
### backend\.env.example

`$lang
# Copy this file to .env and fill in your values.
# Never commit .env to version control.

# PostgreSQL â€” matches the docker-compose service name "db"
DATABASE_URL=postgresql+asyncpg://pharma_user:pharma_pass@db:5432/pharma_qms

# App
APP_NAME="Pharma AI QMS"
APP_VERSION="1.0.0"
DEBUG=false

# JWT â€” generate SECRET_KEY with:
# python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=change-me-generate-a-real-key-before-deploying
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

``n
### backend\Dockerfile

`$lang
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install dependencies first â€” separate layer so Docker cache is reused
# when only source code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

EXPOSE 8000

# --reload is for development; swap to --workers 2 for production
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

``n
### backend\app\main.py

`$lang
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.session import engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s â€” %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


# ---------------------------------------------------------------------------
# Lifespan â€” runs startup / shutdown logic once per process
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    yield
    # Graceful shutdown: close all pooled DB connections
    await engine.dispose()
    logger.info("Database connections closed. Shutdown complete.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Enterprise AI-powered Customer Complaint Management System",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

from app.api.v1.router import api_router

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------
app.include_router(api_router, prefix="/api/v1")


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"], summary="Service health check")
async def health():
    """
    Returns 200 OK when the service is running.
    Used by Docker healthcheck and load balancers.
    Does NOT check database connectivity â€” that is intentional;
    a DB failure should not make the container restart loop.
    """
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }

``n
### backend\app\core\config.py

`$lang
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "Pharma AI QMS"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://pharma_user:pharma_pass@localhost:5432/pharma_qms"

    # JWT
    # Generate a strong key with: python -c "import secrets; print(secrets.token_hex(32))"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """
    Return a cached Settings singleton.
    The @lru_cache ensures .env is read exactly once per process lifetime.
    """
    return Settings()

``n
### backend\app\core\security.py

`$lang
from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

# ---------------------------------------------------------------------------
# Password hashing
# bcrypt is the industry standard â€” it's slow by design to resist brute force
# ---------------------------------------------------------------------------
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the plain-text password."""
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the stored bcrypt hash."""
    return _pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def create_access_token(subject: str, role: str) -> str:
    """
    Create a short-lived access token.

    Payload fields:
      sub  â€” user ID (UUID as string)
      role â€” user's role, embedded to avoid a DB lookup on every request
      type â€” "access", checked during validation to reject refresh tokens
      exp  â€” UTC expiry timestamp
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

    No role is embedded â€” the client uses this only to get a new access token,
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
    Callers are responsible for handling JWTError â†’ HTTP 401.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])

``n
### backend\app\core\dependencies.py

`$lang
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
# tokenUrl tells Swagger where to send the login form â€” used only for the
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
# require_role  â€” role-based access control factory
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
# Typed aliases â€” keep route signatures clean
# ---------------------------------------------------------------------------
CurrentUser = Annotated[User, Depends(get_current_user)]
QualityManager = Annotated[User, Depends(require_role("quality_manager"))]
Investigator = Annotated[User, Depends(require_role("quality_manager", "investigator"))]

``n
### backend\app\db\session.py

`$lang
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# pool_pre_ping=True  â€” tests every connection before use; detects stale
#                       connections that PostgreSQL dropped (e.g. after restart)
# pool_size           â€” number of persistent connections in the pool
# max_overflow        â€” extra connections allowed when pool is exhausted
# ---------------------------------------------------------------------------
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,       # log SQL when DEBUG=true
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
# expire_on_commit=False â€” prevents lazy-load errors after session.commit()
#                          because FastAPI returns data after the session closes
# ---------------------------------------------------------------------------
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


# ---------------------------------------------------------------------------
# Declarative base â€” all ORM models inherit from this
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency â€” yields one session per request
# ---------------------------------------------------------------------------
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency: inject a database session into route handlers.

    - Commits automatically on success.
    - Rolls back on any exception.
    - Always closes the session in the finally block.

    Usage in a route:
        async def my_route(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

``n
### backend\app\models\user.py

`$lang
import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class UserRole(str, enum.Enum):
    """
    Three roles with increasing privilege:
      viewer          â€” read-only access
      investigator    â€” can create complaints and investigations
      quality_manager â€” full access including approvals
    """
    QUALITY_MANAGER = "quality_manager"
    INVESTIGATOR = "investigator"
    VIEWER = "viewer"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Stored as plain string so we can add roles without a DB migration
    role: Mapped[str] = mapped_column(
        String(50), nullable=False, default=UserRole.VIEWER
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"

``n
### backend\app\schemas\auth.py

`$lang
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, field_validator

from app.models.user import UserRole


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class UserRegister(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: UserRole = UserRole.VIEWER

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters.")
        return v

    @field_validator("full_name")
    @classmethod
    def full_name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Full name cannot be blank.")
        return v.strip()


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    # Allow Pydantic to read attributes from SQLAlchemy ORM objects directly
    model_config = {"from_attributes": True}

``n
### backend\app\api\v1\router.py

`$lang
from fastapi import APIRouter
from app.api.v1.auth import router as auth_router

api_router = APIRouter()
api_router.include_router(auth_router)

``n
### backend\app\api\v1\auth.py

`$lang
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    RefreshRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    payload: UserRegister, db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Registers a new user. Passwords are encrypted before saving.
    Raises 400 if the email is already taken.
    """
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        role=payload.role.value,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        await db.commit()
        await db.refresh(user)
        return user
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists.",
        )


# ---------------------------------------------------------------------------
# Login (JSON)
# ---------------------------------------------------------------------------
@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login via JSON payload",
)
async def login_json(
    payload: UserLogin, db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Authenticates a user and returns short-lived access and long-lived refresh tokens.
    """
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive.",
        )

    return {
        "access_token": create_access_token(str(user.id), user.role),
        "refresh_token": create_refresh_token(str(user.id)),
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Login (Form/Swagger)
# ---------------------------------------------------------------------------
@router.post(
    "/swagger-login",
    response_model=TokenResponse,
    summary="Login for Swagger UI (OAuth2)",
    include_in_schema=False,
)
async def login_swagger(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    OAuth2 compatible token login, required by Swagger UI's "Authorize" button.
    """
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    return {
        "access_token": create_access_token(str(user.id), user.role),
        "refresh_token": create_refresh_token(str(user.id)),
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Refresh Token
# ---------------------------------------------------------------------------
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Get a new access token using a refresh token",
)
async def refresh_token(
    payload: RefreshRequest, db: Annotated[AsyncSession, Depends(get_db)]
):
    """
    Verifies a refresh token, fetches the latest user state (including roles),
    and issues a new pair of access and refresh tokens.
    """
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid refresh token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token_payload = decode_token(payload.refresh_token)
    except JWTError:
        raise unauthorized

    if token_payload.get("type") != "refresh":
        raise unauthorized

    user_id = token_payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise unauthorized

    return {
        "access_token": create_access_token(str(user.id), user.role),
        "refresh_token": create_refresh_token(str(user.id)),
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Me
# ---------------------------------------------------------------------------
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user details",
)
async def get_me(current_user: CurrentUser):
    """
    Returns the authenticated user's profile.
    Requires a valid access token in the Authorization header.
    """
    return current_user

``n

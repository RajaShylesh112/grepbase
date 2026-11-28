from __future__ import annotations

from uuid import UUID

import asyncpg

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.auth import (
    AccessTokenResponse,
    LoginRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)


class AuthService:
    """Service handling user registration, login, and JWT lifecycle."""

    def __init__(self, pool: asyncpg.Pool, settings: Settings) -> None:
        self._pool = pool
        self._settings = settings

    async def signup(self, payload: SignupRequest) -> UserResponse:
        """Register a new user with an Argon2-hashed password."""
        email = payload.email.lower()
        password_hash = hash_password(payload.password)

        async with self._pool.acquire() as conn:
            try:
                row = await conn.fetchrow(
                    """
                    INSERT INTO public.users (email, password_hash)
                    VALUES ($1, $2)
                    RETURNING id, email, created_at
                    """,
                    email,
                    password_hash,
                )
            except asyncpg.UniqueViolationError as exc:
                raise ConflictError(
                    "A user with this email already exists.",
                    code="EMAIL_ALREADY_EXISTS",
                ) from exc

        return UserResponse.model_validate(dict(row))

    async def login(self, payload: LoginRequest) -> TokenResponse:
        """Authenticate a user and issue access and refresh tokens."""
        email = payload.email.lower()
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, email, password_hash FROM public.users WHERE email = $1",
                email,
            )

        if row is None or not verify_password(payload.password, row["password_hash"]):
            raise AuthenticationError("Invalid email or password.")

        user_id = row["id"]
        return TokenResponse(
            access_token=create_access_token(user_id, self._settings),
            refresh_token=create_refresh_token(user_id, self._settings),
        )

    async def refresh(self, refresh_token: str) -> AccessTokenResponse:
        """Validate a refresh token and issue a new access token."""
        user_id = decode_token(refresh_token, self._settings, expected_type="refresh")
        async with self._pool.acquire() as conn:
            exists = await conn.fetchval("SELECT 1 FROM public.users WHERE id = $1", user_id)
        if not exists:
            raise AuthenticationError("User no longer exists.", code="INVALID_TOKEN")

        return AccessTokenResponse(access_token=create_access_token(user_id, self._settings))

    async def get_user_by_id(self, user_id: UUID) -> UserResponse:
        """Fetch a user profile by ID."""
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, email, created_at FROM public.users WHERE id = $1",
                user_id,
            )
        if row is None:
            raise AuthenticationError("User not found.", code="INVALID_TOKEN")
        return UserResponse.model_validate(dict(row))

"""JWT authentication, password hashing, and server-side RBAC enforcement."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from database.connection import get_db
from database.repositories import AuditRepository, UserRepository
from shared.constants import ROLE_PERMISSIONS

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedUser:
    user_id: str
    username: str
    email: str
    role: str


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_demo_password_hash() -> str:
    """
    Demo auth password comes strictly from DEMO_AUTH_PASSWORD env config,
    never from users.csv (which contains only metadata/roles).
    """
    return hash_password(get_settings().demo_auth_password)


def create_access_token(user: AuthenticatedUser) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": user.user_id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role.upper(), frozenset())


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Sign in via POST /api/v1/auth/login.",
        )
    payload = decode_access_token(credentials.credentials)
    user_id = str(payload.get("sub", ""))
    user_repo = UserRepository(db)
    db_user = user_repo.get_by_id(user_id)
    if db_user is None or not db_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found.",
        )
    return AuthenticatedUser(
        user_id=db_user.user_id,
        username=db_user.username,
        email=db_user.email,
        role=db_user.role,
    )


def require_permission(permission: str):
    """FastAPI dependency factory enforcing RBAC and auditing ACCESS_DENIED events."""

    def _checker(
        request: Request,
        current_user: AuthenticatedUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> AuthenticatedUser:
        if not has_permission(current_user.role, permission):
            AuditRepository(db).record(
                user_id=current_user.user_id,
                action="ACCESS_DENIED",
                resource_id=request.url.path,
                details=f"Role {current_user.role} denied permission '{permission}' on {request.method} {request.url.path}.",
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks required permission '{permission}'.",
            )
        return current_user

    return _checker

"""Real authentication (bcrypt) and ADMIN-only user management endpoints."""

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import (
    AuthenticatedUser,
    create_access_token,
    get_current_user,
    hash_password,
    require_permission,
    verify_password,
)
from backend.app.schemas import (
    LoginRequest,
    LoginResponse,
    UserCreateRequest,
    UserSummary,
    UserUpdateRequest,
)
from database.connection import get_db
from database.repositories import AuditRepository, UserRepository
from database.schema.models import AuthCredential, User
from shared.constants import ROLE_PERMISSIONS

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])

ROLE_DESCRIPTIONS = {
    "ADMIN": "Full platform control: manage users & roles, trigger RAG ingestion & evaluations, approve/reject drafts, view audit logs, and access all operational dashboards.",
    "MANAGER": "Operational leadership: view all dashboards & shipments, chat with AI assistant, create/update tasks, approve/reject customer notification drafts, view audit logs & evaluations.",
    "ANALYST": "Day-to-day operations: monitor shipments, view analytics, chat with AI assistant, create/update tasks, and prepare PENDING_APPROVAL notification drafts (cannot approve).",
    "AUDITOR": "Compliance & governance (read-only): view shipments, analytics, tasks, drafts, audit logs, and evaluation results (cannot mutate data or approve drafts).",
}


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user_repo = UserRepository(db)
    user = user_repo.get_by_username(payload.username.strip())

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    cred = db.get(AuthCredential, user.user_id)
    if cred is None or not verify_password(payload.password, cred.password_hash):
        AuditRepository(db).record(
            user_id=user.user_id,
            action="ACCESS_DENIED",
            resource_id="/api/v1/auth/login",
            details=f"Failed login attempt for user '{user.username}'.",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    auth_user = AuthenticatedUser(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
    )
    token = create_access_token(auth_user)
    perms = sorted(ROLE_PERMISSIONS.get(user.role.upper(), frozenset()))
    return LoginResponse(
        access_token=token,
        user=UserSummary(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
        ),
        permissions=perms,
    )


@router.get("/me")
def me(current_user: AuthenticatedUser = Depends(get_current_user)):
    perms = sorted(ROLE_PERMISSIONS.get(current_user.role.upper(), frozenset()))
    return {
        "user": {
            "user_id": current_user.user_id,
            "username": current_user.username,
            "email": current_user.email,
            "role": current_user.role,
            "is_active": True,
        },
        "permissions": perms,
        "role_description": ROLE_DESCRIPTIONS.get(current_user.role.upper(), ""),
    }


@router.get("/roles")
def get_role_matrix():
    """Public role capability matrix (metadata only; no user accounts or secrets)."""
    return {
        "roles": [
            {
                "role": role,
                "description": ROLE_DESCRIPTIONS.get(role, ""),
                "permissions": sorted(perms),
            }
            for role, perms in ROLE_PERMISSIONS.items()
        ]
    }


@router.get("/users", response_model=list[UserSummary])
def list_users(
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("users:manage")),
):
    """ADMIN only: list all platform accounts that have login credentials."""
    stmt = (
        select(User)
        .join(AuthCredential, User.user_id == AuthCredential.user_id)
        .order_by(User.created_at.asc() if hasattr(User, "created_at") else User.user_id.asc())
    )
    users = db.scalars(stmt).all()
    return [
        UserSummary(
            user_id=u.user_id,
            username=u.username,
            email=u.email,
            role=u.role,
            is_active=u.is_active,
        )
        for u in users
    ]


@router.post("/users", response_model=UserSummary, status_code=201)
def create_user(
    payload: UserCreateRequest,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_permission("users:manage")),
):
    """ADMIN only: create a new authenticated user with bcrypt password hash."""
    username = payload.username.strip()
    email = payload.email.strip().lower()
    if UserRepository(db).get_by_username(username):
        raise HTTPException(status_code=409, detail=f"Username '{username}' already exists.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail=f"Email '{email}' already exists.")

    now = datetime.now(timezone.utc)
    user_id = f"USR-{uuid.uuid4().hex[:8].upper()}"
    new_user = User(
        user_id=user_id,
        username=username,
        email=email,
        role=payload.role.upper(),
        is_active=True,
    )
    cred = AuthCredential(
        user_id=user_id,
        password_hash=hash_password(payload.password),
        created_at=now,
        updated_at=now,
    )
    db.add(new_user)
    db.flush()
    db.add(cred)
    db.commit()
    db.refresh(new_user)

    AuditRepository(db).record(
        user_id=admin.user_id,
        action="CREATE_USER",
        resource_id=user_id,
        details=f"Admin created user '{username}' with role {new_user.role}.",
    )
    return UserSummary(
        user_id=new_user.user_id,
        username=new_user.username,
        email=new_user.email,
        role=new_user.role,
        is_active=new_user.is_active,
    )


@router.patch("/users/{user_id}", response_model=UserSummary)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_permission("users:manage")),
):
    """ADMIN only: update user role or active status."""
    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    if user.user_id == admin.user_id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")
    if payload.role is not None:
        user.role = payload.role.upper()
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)

    AuditRepository(db).record(
        user_id=admin.user_id,
        action="UPDATE_USER",
        resource_id=user.user_id,
        details=f"Admin updated user '{user.username}': role={user.role}, is_active={user.is_active}.",
    )
    return UserSummary(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
    )

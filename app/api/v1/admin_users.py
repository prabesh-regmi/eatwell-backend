from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.users_admin import (
    AdminUserBulkDeleteRequest,
    AdminUserPublic,
    AdminUserSearchResult,
    AdminUserUpdate,
    EnrollUserRequest,
)
from app.services.users_admin import UsersAdminService

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


@router.get("", response_model=AdminUserSearchResult)
def list_users(
    _actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_USERS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AdminUserSearchResult:
    return UsersAdminService(db).list_users(q, limit=limit, offset=offset)


@router.post("/bulk-delete", response_model=MessageResponse)
def bulk_delete_users(
    body: AdminUserBulkDeleteRequest,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_USERS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    count = UsersAdminService(db).delete_users(body.ids, actor)
    return MessageResponse(
        message=f"Deleted {count} user{'s' if count != 1 else ''}",
    )


@router.patch("/{user_id}", response_model=AdminUserPublic)
def update_user(
    user_id: str,
    body: AdminUserUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_USERS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUserPublic:
    return UsersAdminService(db).update_user(user_id, body, actor)


@router.post("/{user_id}/enroll", response_model=AdminUserPublic)
def enroll_user(
    user_id: str,
    body: EnrollUserRequest,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_USERS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUserPublic:
    return UsersAdminService(db).enroll(user_id, body, actor)


@router.delete("/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_USERS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    UsersAdminService(db).delete_user(user_id, actor)
    return MessageResponse(message="User deleted")

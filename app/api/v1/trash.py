from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.trash import (
    TrashDetail,
    TrashItem,
    TrashItemType,
    TrashListResponse,
    TrashRestoreRequest,
)
from app.services.trash import TrashService

router = APIRouter(prefix="/trash", tags=["trash"])


@router.get("", response_model=TrashListResponse)
def list_trash(
    _actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
    type: Annotated[TrashItemType | None, Query()] = None,
    deleted_by: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
) -> TrashListResponse:
    return TrashService(db).list_trash(type_filter=type, deleted_by=deleted_by, q=q)


@router.get("/{item_type}/{item_id}", response_model=TrashDetail)
def get_trash_item(
    item_type: TrashItemType,
    item_id: str,
    _actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> TrashDetail:
    return TrashService(db).get_item(item_type, item_id)


@router.post("/restore", response_model=list[TrashItem])
def restore_many(
    body: TrashRestoreRequest,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> list[TrashItem]:
    return TrashService(db).restore_many(body.items, actor)


@router.post("/{item_type}/{item_id}/restore", response_model=TrashItem)
def restore_single(
    item_type: TrashItemType,
    item_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> TrashItem:
    from app.schemas.trash import TrashItemRef
    results = TrashService(db).restore_many([TrashItemRef(type=item_type, id=item_id)], actor)
    return results[0]


@router.delete("/{item_type}/{item_id}", response_model=MessageResponse)
def hard_delete_trash_item(
    item_type: TrashItemType,
    item_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    TrashService(db).hard_delete_item(item_type, item_id, actor)
    return MessageResponse(message="Item permanently deleted")

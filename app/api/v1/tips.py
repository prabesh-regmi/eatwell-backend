from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.content import TipCreate, TipPublic, TipUpdate
from app.services.content import TipService

router = APIRouter(prefix="/tips", tags=["tips"])


@router.get("", response_model=list[TipPublic])
def list_tips(
    _actor: Annotated[User, Depends(require_permissions(Permission.CONTENT_SKILLS_TIPS_READ))],
    db: Annotated[Session, Depends(get_db)],
) -> list[TipPublic]:
    return TipService(db).list_all()


@router.post("", response_model=TipPublic)
def create_tip(
    body: TipCreate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> TipPublic:
    return TipService(db).create(body, actor)


@router.get("/{tip_id}", response_model=TipPublic)
def get_tip(
    tip_id: str,
    _actor: Annotated[User, Depends(require_permissions(Permission.CONTENT_SKILLS_TIPS_READ))],
    db: Annotated[Session, Depends(get_db)],
) -> TipPublic:
    return TipService(db).get(tip_id)


@router.patch("/{tip_id}", response_model=TipPublic)
def update_tip(
    tip_id: str,
    body: TipUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> TipPublic:
    return TipService(db).update(tip_id, body, actor)


@router.delete("/{tip_id}", response_model=TipPublic)
def delete_tip(
    tip_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> TipPublic:
    return TipService(db).delete(tip_id, actor)


@router.post("/{tip_id}/restore", response_model=TipPublic)
def restore_tip(
    tip_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> TipPublic:
    return TipService(db).restore(tip_id, actor)


@router.delete("/{tip_id}/hard", response_model=MessageResponse)
def hard_delete_tip(
    tip_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    TipService(db).hard_delete(tip_id, actor)
    return MessageResponse(message="Tip permanently deleted")

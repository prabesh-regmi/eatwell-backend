from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.content import SkillCreate, SkillPublic, SkillUpdate
from app.services.content import SkillService

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[SkillPublic])
def list_skills(
    _actor: Annotated[User, Depends(require_permissions(Permission.CONTENT_SKILLS_TIPS_READ))],
    db: Annotated[Session, Depends(get_db)],
) -> list[SkillPublic]:
    return SkillService(db).list_all()


@router.post("", response_model=SkillPublic)
def create_skill(
    body: SkillCreate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> SkillPublic:
    return SkillService(db).create(body, actor)


@router.get("/{skill_id}", response_model=SkillPublic)
def get_skill(
    skill_id: str,
    _actor: Annotated[User, Depends(require_permissions(Permission.CONTENT_SKILLS_TIPS_READ))],
    db: Annotated[Session, Depends(get_db)],
) -> SkillPublic:
    return SkillService(db).get(skill_id)


@router.patch("/{skill_id}", response_model=SkillPublic)
def update_skill(
    skill_id: str,
    body: SkillUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> SkillPublic:
    return SkillService(db).update(skill_id, body, actor)


@router.delete("/{skill_id}", response_model=SkillPublic)
def delete_skill(
    skill_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_SKILLS_TIPS_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> SkillPublic:
    return SkillService(db).delete(skill_id, actor)


@router.post("/{skill_id}/restore", response_model=SkillPublic)
def restore_skill(
    skill_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> SkillPublic:
    return SkillService(db).restore(skill_id, actor)


@router.delete("/{skill_id}/hard", response_model=MessageResponse)
def hard_delete_skill(
    skill_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    SkillService(db).hard_delete(skill_id, actor)
    return MessageResponse(message="Skill permanently deleted")

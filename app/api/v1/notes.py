from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.engagement import NoteCreate, NotePublic, NoteUpdate
from app.services.engagement import EngagementService

router = APIRouter(prefix="/notes", tags=["notes"])


@router.get("", response_model=list[NotePublic])
def list_notes(
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
    recipe_id: Annotated[str | None, Query()] = None,
) -> list[NotePublic]:
    return EngagementService(db).list_notes(user, recipe_id=recipe_id)


@router.post("", response_model=NotePublic)
def create_note(
    body: NoteCreate,
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> NotePublic:
    return EngagementService(db).create_note(user, body)


@router.patch("/{note_id}", response_model=NotePublic)
def update_note(
    note_id: str,
    body: NoteUpdate,
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> NotePublic:
    return EngagementService(db).update_note(user, note_id, body)


@router.delete("/{note_id}", response_model=MessageResponse)
def delete_note(
    note_id: str,
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    EngagementService(db).delete_note(user, note_id)
    return MessageResponse(message="Note deleted")

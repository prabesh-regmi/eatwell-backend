from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.engagement import (
    FavoritePublic,
    FavoriteToggleRequest,
    FavoriteToggleResponse,
)
from app.services.engagement import EngagementService

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.get("", response_model=list[FavoritePublic])
def list_favorites(
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> list[FavoritePublic]:
    return EngagementService(db).list_favorites(user)


@router.post("/toggle", response_model=FavoriteToggleResponse)
def toggle_favorite(
    body: FavoriteToggleRequest,
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> FavoriteToggleResponse:
    return EngagementService(db).toggle_favorite(user, body.target_type, body.target_id)

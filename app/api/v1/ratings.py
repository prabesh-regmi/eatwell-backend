from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.engagement import RatingPublic, RatingUpsertRequest
from app.services.engagement import EngagementService

router = APIRouter(prefix="/ratings", tags=["ratings"])


@router.put("", response_model=RatingPublic)
def upsert_rating(
    body: RatingUpsertRequest,
    user: Annotated[User, Depends(require_permissions(Permission.ENGAGEMENT_FAVORITES_RATINGS_NOTES))],
    db: Annotated[Session, Depends(get_db)],
) -> RatingPublic:
    return EngagementService(db).upsert_rating(user, body)

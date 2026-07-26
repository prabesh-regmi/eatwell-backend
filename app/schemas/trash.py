from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, computed_field

from app.schemas.content import SkillPublic, TipPublic
from app.schemas.recipes import RecipePublic


TrashItemType = Literal["recipe", "skill", "tip"]

TRASH_RETENTION_DAYS = 30


class TrashItem(BaseModel):
    type: TrashItemType
    id: str
    name: str
    thumb_key: str | None = None
    deleted_at: datetime
    deleted_by_user_id: str | None = None
    deleted_by_name: str | None = None
    is_protected: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def purge_after(self) -> datetime:
        return self.deleted_at + timedelta(days=TRASH_RETENTION_DAYS)


class TrashDetail(TrashItem):
    """Trash meta plus the full public entity for the detail page."""

    description: str | None = None
    vimeo_id: str | None = None
    ingredients: str | None = None
    allergens: str | None = None
    recipe_fact: str | None = None
    survey_url: str | None = None
    image_key: str | None = None
    avg_rating: float | None = None
    num_ratings: int | None = None
    num_favorites: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None
    assets: list[dict[str, Any]] | None = None
    recipe: RecipePublic | None = None
    skill: SkillPublic | None = None
    tip: TipPublic | None = None


class TrashDeleter(BaseModel):
    id: str
    name: str
    email: str


class TrashListResponse(BaseModel):
    items: list[TrashItem]
    deleters: list[TrashDeleter]


class TrashItemRef(BaseModel):
    type: TrashItemType
    id: str


class TrashRestoreRequest(BaseModel):
    items: list[TrashItemRef]

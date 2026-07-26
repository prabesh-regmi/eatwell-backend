from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TargetType = Literal["recipe", "skill", "tip"]


class FavoriteToggleRequest(BaseModel):
    target_type: TargetType
    target_id: str = Field(min_length=1)


class FavoritePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    target_type: str
    target_id: str
    created_at: datetime


class FavoriteToggleResponse(BaseModel):
    favorited: bool
    favorite: FavoritePublic | None = None


class RatingUpsertRequest(BaseModel):
    recipe_id: str = Field(min_length=1)
    stars: float = Field(ge=0.5, le=5.0)


class RatingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    recipe_id: str
    stars: float
    created_at: datetime
    updated_at: datetime


class NoteCreate(BaseModel):
    recipe_id: str = Field(min_length=1)
    body: str = Field(min_length=1, max_length=10_000)


class NoteUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=10_000)


class NotePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    recipe_id: str
    body: str
    created_at: datetime
    updated_at: datetime

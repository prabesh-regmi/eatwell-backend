from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RecipeAssetInput(BaseModel):
    storage_key: str = Field(min_length=1, max_length=512)
    kind: str = Field(min_length=1, max_length=32)
    sort_order: int = 0
    content_type: str | None = Field(default=None, max_length=128)


class RecipeAssetPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    storage_key: str
    kind: str
    sort_order: int
    content_type: str | None
    url: str | None = None


class RecipeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    ingredients: str | None = None
    allergens: str | None = None
    recipe_fact: str | None = None
    vimeo_id: str | None = Field(default=None, max_length=64)
    survey_url: str | None = Field(default=None, max_length=512)
    skill_id: str | None = None
    tip_id: str | None = None
    is_protected: bool = False
    assets: list[RecipeAssetInput] | None = None


class RecipeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    ingredients: str | None = None
    allergens: str | None = None
    recipe_fact: str | None = None
    vimeo_id: str | None = Field(default=None, max_length=64)
    survey_url: str | None = Field(default=None, max_length=512)
    skill_id: str | None = None
    tip_id: str | None = None
    is_protected: bool | None = None
    assets: list[RecipeAssetInput] | None = None


class RecipeAssetReplace(BaseModel):
    storage_key: str = Field(min_length=1, max_length=512)
    content_type: str | None = Field(default=None, max_length=128)


class RecipePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    ingredients: str | None
    allergens: str | None
    recipe_fact: str | None
    vimeo_id: str | None
    survey_url: str | None
    skill_id: str | None
    tip_id: str | None
    avg_rating: float
    num_ratings: int
    num_favorites: int
    is_protected: bool
    deleted_at: datetime | None
    deleted_by_user_id: str | None = None
    deleted_by_name: str | None = None
    created_at: datetime
    updated_at: datetime
    created_by_user_id: str | None = None
    updated_by_user_id: str | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None
    assets: list[RecipeAssetPublic] = []
    # Present when listed via a program context
    week: int | None = None
    program_id: str | None = None

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    vimeo_id: str | None = Field(default=None, max_length=64)
    description: str | None = None
    image_key: str | None = Field(default=None, max_length=512)


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    vimeo_id: str | None = Field(default=None, max_length=64)
    description: str | None = None
    image_key: str | None = Field(default=None, max_length=512)


class SkillPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    vimeo_id: str | None
    description: str | None
    image_key: str | None
    deleted_at: datetime | None = None
    deleted_by_user_id: str | None = None
    deleted_by_name: str | None = None
    created_at: datetime
    updated_at: datetime | None = None
    created_by_user_id: str | None = None
    updated_by_user_id: str | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None


class TipCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    vimeo_id: str | None = Field(default=None, max_length=64)
    description: str | None = None
    image_key: str | None = Field(default=None, max_length=512)


class TipUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    vimeo_id: str | None = Field(default=None, max_length=64)
    description: str | None = None
    image_key: str | None = Field(default=None, max_length=512)


class TipPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    vimeo_id: str | None
    description: str | None
    image_key: str | None
    deleted_at: datetime | None = None
    deleted_by_user_id: str | None = None
    deleted_by_name: str | None = None
    created_at: datetime
    updated_at: datetime | None = None
    created_by_user_id: str | None = None
    updated_by_user_id: str | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None

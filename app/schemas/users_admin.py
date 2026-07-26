from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.permissions import Role
from app.schemas.auth import UserPublic


class AdminUserUpdate(BaseModel):
    role: Role | None = None
    sponsor_client_id: str | None = None
    program_id: str | None = None


class EnrollUserRequest(BaseModel):
    program_id: str = Field(min_length=1)


class AdminUserPublic(UserPublic):
    model_config = ConfigDict(from_attributes=True)

    program_id: str | None = None
    program_name: str | None = None
    sponsor_client_name: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    created_by_user_id: str | None = None
    updated_by_user_id: str | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None


class AdminUserSearchResult(BaseModel):
    items: list[AdminUserPublic]
    total: int


class AdminUserBulkDeleteRequest(BaseModel):
    ids: list[str] = Field(min_length=1)

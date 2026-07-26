from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.permissions import Role


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    remember_me: bool = False


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    invite_token: str = Field(min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)


class ProfileUpdateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=7, max_length=40)
    delivery_address: str = Field(min_length=1, max_length=500)
    photo_url: str | None = Field(default=None, max_length=512)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8)
    new_password: str = Field(min_length=8)


class GuideProgressPublic(BaseModel):
    status: Literal["completed", "skipped"]
    version: int = 1
    updated_at: datetime | None = None


class GuideProgressUpdate(BaseModel):
    status: Literal["completed", "skipped"]
    version: int = Field(default=1, ge=1, le=10_000)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    role: Role
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    delivery_address: str | None = None
    photo_url: str | None = None
    profile_completed: bool
    sponsor_client_id: str | None = None
    provider: str = "password"
    creation_source: str = "INVITE"
    permissions: list[str] = []
    times_visited: int = 0
    guides: dict[str, GuideProgressPublic] = {}


class InvitationCreateRequest(BaseModel):
    email: EmailStr | None = None
    kind: Literal["email", "open"] = "email"
    max_uses: int = Field(default=1, ge=1, le=500)
    role_hint: Role = Role.USER
    program_id: str | None = None
    sponsor_client_id: str | None = None
    expires_at: datetime | None = None
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class InvitationPublic(BaseModel):
    email: EmailStr | None
    kind: str
    max_uses: int
    use_count: int
    role_hint: Role
    program_id: str | None
    sponsor_client_id: str | None
    expires_at: datetime
    accepted: bool


class InvitationCreateResponse(BaseModel):
    id: str
    email: EmailStr | None
    kind: str
    max_uses: int
    use_count: int
    role_hint: Role
    expires_at: datetime
    invite_url: str
    redeem_token: str | None = None
    # Returned only in dry-run / development to ease local testing
    token: str | None = None


class InvitationAdminItem(BaseModel):
    id: str
    email: EmailStr | None
    kind: str
    role_hint: Role
    program_id: str | None
    max_uses: int
    use_count: int
    expires_at: datetime
    created_at: datetime
    invite_url: str | None
    accepted_at: datetime | None


class InvitationListResponse(BaseModel):
    items: list[InvitationAdminItem]


class MessageResponse(BaseModel):
    message: str

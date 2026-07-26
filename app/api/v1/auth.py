from re import fullmatch
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import CurrentUser, RefreshSession, get_refresh_session, require_permissions
from app.models import User
from app.repositories.users import UserRepository
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GuideProgressUpdate,
    LoginRequest,
    MessageResponse,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserPublic,
)
from app.services.auth import AuthService, _user_public

router = APIRouter(prefix="/auth", tags=["auth"])

_GUIDE_KEY_RE = r"^[a-z][a-z0-9_]{1,62}$"


def _set_refresh_cookie(response: Response, refresh_token: str, *, remember: bool) -> None:
    settings = get_settings()
    kwargs: dict = {
        "key": settings.refresh_cookie_name,
        "value": refresh_token,
        "httponly": True,
        "secure": settings.refresh_cookie_secure,
        "samesite": settings.refresh_cookie_samesite,
        "path": settings.refresh_cookie_path,
    }
    if remember:
        kwargs["max_age"] = settings.refresh_token_expire_days * 24 * 60 * 60
    response.set_cookie(**kwargs)


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
    )


def _to_public(user: User, db: Session) -> UserPublic:
    return _user_public(user, users=UserRepository(db))


@router.post("/register", response_model=TokenResponse)
def register(
    body: RegisterRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    _user, tokens, refresh = AuthService(db).register_with_invite(
        email=str(body.email),
        password=body.password,
        invite_token=body.invite_token,
    )
    _set_refresh_cookie(response, refresh, remember=True)
    return tokens


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    _user, tokens, refresh = AuthService(db).login(
        str(body.email), body.password, remember_me=body.remember_me
    )
    _set_refresh_cookie(response, refresh, remember=body.remember_me)
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    session: Annotated[RefreshSession, Depends(get_refresh_session)],
) -> TokenResponse:
    user = UserRepository(db).get_by_id(session.user_id)
    assert user is not None
    tokens, refresh = AuthService(db).issue_tokens(user, remember=session.remember)
    _set_refresh_cookie(response, refresh, remember=session.remember)
    return tokens


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response) -> MessageResponse:
    _clear_refresh_cookie(response)
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=UserPublic)
def me(user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> UserPublic:
    return _to_public(user, db)


@router.put("/me/guides/{guide_key}", response_model=UserPublic)
def upsert_guide_progress(
    guide_key: str,
    body: GuideProgressUpdate,
    user: Annotated[User, Depends(require_permissions(Permission.PROFILE_READ_UPDATE_SELF))],
    db: Annotated[Session, Depends(get_db)],
) -> UserPublic:
    if not fullmatch(_GUIDE_KEY_RE, guide_key):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid guide_key",
        )
    return AuthService(db).upsert_guide_progress(
        user,
        guide_key=guide_key,
        status=body.status,
        version=body.version,
    )


@router.patch("/me/profile", response_model=UserPublic)
def complete_profile(
    body: ProfileUpdateRequest,
    user: Annotated[User, Depends(require_permissions(Permission.PROFILE_READ_UPDATE_SELF))],
    db: Annotated[Session, Depends(get_db)],
) -> UserPublic:
    return AuthService(db).complete_profile(
        user,
        first_name=body.first_name,
        last_name=body.last_name,
        phone=body.phone,
        delivery_address=body.delivery_address,
        photo_url=body.photo_url,
    )


@router.post("/me/password", response_model=MessageResponse)
def change_password(
    body: ChangePasswordRequest,
    user: Annotated[User, Depends(require_permissions(Permission.PROFILE_READ_UPDATE_SELF))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    AuthService(db).change_password(
        user,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return MessageResponse(message="Password updated")


@router.delete("/me", response_model=MessageResponse)
def delete_account(
    response: Response,
    user: Annotated[User, Depends(require_permissions(Permission.PROFILE_READ_UPDATE_SELF))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    AuthService(db).delete_account(user)
    _clear_refresh_cookie(response)
    return MessageResponse(message="Account deleted")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    body: ForgotPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    AuthService(db).forgot_password(str(body.email))
    return MessageResponse(message="If that email exists, a reset link was sent")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    body: ResetPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    AuthService(db).reset_password(body.token, body.password)
    return MessageResponse(message="Password updated")

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import CurrentUser, require_permissions
from app.models import User
from app.schemas.auth import (
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationListResponse,
    InvitationPublic,
    MessageResponse,
    UserPublic,
)
from app.services.auth import AuthService

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.get("", response_model=InvitationListResponse)
def list_invitations(
    _actor: Annotated[User, Depends(require_permissions(Permission.INVITES_CREATE))],
    db: Annotated[Session, Depends(get_db)],
) -> InvitationListResponse:
    return AuthService(db).list_invitations()


@router.post("", response_model=InvitationCreateResponse)
def create_invitation(
    body: InvitationCreateRequest,
    actor: Annotated[User, Depends(require_permissions(Permission.INVITES_CREATE))],
    db: Annotated[Session, Depends(get_db)],
) -> InvitationCreateResponse:
    return AuthService(db).create_invitation(actor=actor, body=body)


@router.delete("/manage/{invitation_id}", response_model=MessageResponse)
def delete_invitation(
    invitation_id: str,
    _actor: Annotated[User, Depends(require_permissions(Permission.INVITES_CREATE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    AuthService(db).delete_invitation(invitation_id)
    return MessageResponse(message="Invitation deleted")


@router.get("/{token}", response_model=InvitationPublic)
def validate_invitation(
    token: str,
    db: Annotated[Session, Depends(get_db)],
) -> InvitationPublic:
    return AuthService(db).get_invitation_public(token)


@router.post("/{token}/accept", response_model=UserPublic)
def accept_invitation(
    token: str,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> UserPublic:
    return AuthService(db).accept_invite_existing_user(user=user, invite_token=token)

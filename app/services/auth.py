import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.permissions import Role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models import (
    Enrollment,
    EnrollmentStatus,
    Invitation,
    PasswordResetToken,
    User,
)
from app.repositories.programs import ProgramRepository
from app.repositories.users import (
    EnrollmentRepository,
    InvitationRepository,
    PasswordResetRepository,
    UserRepository,
)
from app.schemas.auth import (
    InvitationAdminItem,
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationListResponse,
    InvitationPublic,
    GuideProgressPublic,
    TokenResponse,
    UserPublic,
)
from app.services.email import EmailService
from app.services.activity import log_activity

logger = logging.getLogger(__name__)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _guides_map(user: User, users: UserRepository | None = None) -> dict[str, GuideProgressPublic]:
    rows = list(getattr(user, "guide_progress", None) or [])
    if not rows and users is not None:
        rows = users.list_guide_progress(user.id)
    return {
        row.guide_key: GuideProgressPublic(
            status=row.status,  # type: ignore[arg-type]
            version=row.version,
            updated_at=row.updated_at,
        )
        for row in rows
    }


def _user_public(user: User, *, users: UserRepository | None = None) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        role=user.role,
        first_name=user.first_name,
        last_name=user.last_name,
        phone=user.phone,
        delivery_address=user.delivery_address,
        photo_url=user.photo_url,
        profile_completed=user.profile_completed,
        sponsor_client_id=user.sponsor_client_id,
        provider=user.provider,
        creation_source=user.creation_source,
        permissions=user.permissions,
        times_visited=user.times_visited,
        guides=_guides_map(user, users),
    )


def _invite_accepted(invitation: Invitation) -> bool:
    if invitation.kind == "open":
        return invitation.use_count >= invitation.max_uses or invitation.accepted_at is not None
    return invitation.accepted_at is not None


def _invite_url(settings: Settings, raw_token: str | None) -> str | None:
    if not raw_token:
        return None
    return f"{settings.frontend_url.rstrip('/')}/invite?token={raw_token}"


class AuthService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.users = UserRepository(db)
        self.invitations = InvitationRepository(db)
        self.enrollments = EnrollmentRepository(db)
        self.programs = ProgramRepository(db)
        self.reset_tokens = PasswordResetRepository(db)
        self.email = EmailService(self.settings)

    def issue_tokens(self, user: User, *, remember: bool = False) -> tuple[TokenResponse, str]:
        access = create_access_token(subject=user.id, role=user.role.value)
        refresh = create_refresh_token(subject=user.id, remember=remember)
        return (
            TokenResponse(
                access_token=access,
                expires_in=self.settings.access_token_expire_minutes * 60,
            ),
            refresh,
        )

    def login(
        self, email: str, password: str, *, remember_me: bool = False
    ) -> tuple[User, TokenResponse, str]:
        user = self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user.times_visited += 1
        self.db.commit()
        self.db.refresh(user)
        tokens, refresh = self.issue_tokens(user, remember=remember_me)
        return user, tokens, refresh

    def register_with_invite(
        self, *, email: str, password: str, invite_token: str
    ) -> tuple[User, TokenResponse, str]:
        invitation = self._get_valid_invitation(invite_token)
        if invitation.kind != "open":
            if not invitation.email or invitation.email.lower() != email.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email does not match invitation",
                )
        if self.users.get_by_email(email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

        user = User(
            email=email.lower(),
            hashed_password=hash_password(password),
            role=invitation.role_hint,
            sponsor_client_id=invitation.sponsor_client_id,
            profile_completed=False,
            provider="password",
            creation_source="INVITE",
            created_by_user_id=invitation.created_by_user_id,
            updated_by_user_id=invitation.created_by_user_id,
        )
        self.users.add(user)
        self._accept_invitation(invitation, user)
        log_activity(
            self.db,
            actor=None,
            action="create",
            entity_type="user",
            entity_id=user.id,
            summary=f"Registered user {user.email} via invitation",
            meta={
                "invitation_id": invitation.id,
                "created_by_user_id": invitation.created_by_user_id,
            },
        )
        self.db.commit()
        self.db.refresh(user)
        try:
            self.email.send_welcome(to=user.email, first_name=user.first_name)
        except Exception:
            logger.exception("Failed to send welcome email to %s", user.email)
        tokens, refresh = self.issue_tokens(user, remember=True)
        return user, tokens, refresh

    def accept_invite_existing_user(self, *, user: User, invite_token: str) -> UserPublic:
        invitation = self._get_valid_invitation(invite_token)
        if invitation.kind != "open":
            if not invitation.email or invitation.email.lower() != user.email.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email does not match invitation",
                )
        # Admins keep their role and never join programs as participants.
        if user.role == Role.ADMIN and invitation.role_hint == Role.USER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators cannot participate in programs",
            )
        if user.role == Role.USER:
            active = self.enrollments.get_active_for_user(user.id)
            if active is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="User already has an active program enrollment",
                )
        self._accept_invitation(invitation, user)
        if invitation.sponsor_client_id:
            user.sponsor_client_id = invitation.sponsor_client_id
        self.db.commit()
        self.db.refresh(user)
        return _user_public(user, users=self.users)

    def create_invitation(
        self,
        *,
        actor: User,
        body: InvitationCreateRequest,
    ) -> InvitationCreateResponse:
        if actor.role != Role.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

        kind = body.kind
        email = str(body.email).lower() if body.email else None
        if kind == "email" and not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="email is required for email invitations",
            )
        if body.role_hint == Role.USER and not body.program_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="program_id is required for USER invitations",
            )
        if body.program_id and not self.programs.get_by_id(body.program_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")

        raw = secrets.token_urlsafe(32)
        if body.expires_at is not None:
            expires = body.expires_at
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=UTC)
        elif body.expires_in_days is not None:
            expires = datetime.now(UTC) + timedelta(days=body.expires_in_days)
        else:
            expires = datetime.now(UTC) + timedelta(days=self.settings.invitation_expire_days)

        invitation = Invitation(
            email=email,
            token_hash=_hash_token(raw),
            kind=kind,
            max_uses=body.max_uses,
            use_count=0,
            redeem_token=raw,
            role_hint=body.role_hint,
            program_id=body.program_id,
            sponsor_client_id=body.sponsor_client_id,
            created_by_user_id=actor.id,
            expires_at=expires,
        )
        self.invitations.add(invitation)
        self.db.commit()

        invite_url = _invite_url(self.settings, raw) or ""
        if kind == "email" and email:
            self.email.send_invitation(to=email, invite_url=invite_url)
        return InvitationCreateResponse(
            id=invitation.id,
            email=invitation.email,
            kind=invitation.kind,
            max_uses=invitation.max_uses,
            use_count=invitation.use_count,
            role_hint=invitation.role_hint,
            expires_at=invitation.expires_at,
            invite_url=invite_url,
            redeem_token=raw,
            token=raw if self.settings.email_dry_run or self.settings.debug else None,
        )

    def list_invitations(self) -> InvitationListResponse:
        items: list[InvitationAdminItem] = []
        for invitation in self.invitations.list_all():
            items.append(
                InvitationAdminItem(
                    id=invitation.id,
                    email=invitation.email,
                    kind=invitation.kind,
                    role_hint=invitation.role_hint,
                    program_id=invitation.program_id,
                    max_uses=invitation.max_uses,
                    use_count=invitation.use_count,
                    expires_at=invitation.expires_at,
                    created_at=invitation.created_at,
                    invite_url=_invite_url(self.settings, invitation.redeem_token),
                    accepted_at=invitation.accepted_at,
                )
            )
        return InvitationListResponse(items=items)

    def delete_invitation(self, invitation_id: str) -> None:
        invitation = self.invitations.get_by_id(invitation_id)
        if not invitation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invitation not found")
        if invitation.kind != "open":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only open invitations can be deleted",
            )
        self.invitations.delete(invitation)
        self.db.commit()

    def get_invitation_public(self, raw_token: str) -> InvitationPublic:
        invitation = self._get_valid_invitation(raw_token)
        return InvitationPublic(
            email=invitation.email,
            kind=invitation.kind,
            max_uses=invitation.max_uses,
            use_count=invitation.use_count,
            role_hint=invitation.role_hint,
            program_id=invitation.program_id,
            sponsor_client_id=invitation.sponsor_client_id,
            expires_at=invitation.expires_at,
            accepted=_invite_accepted(invitation),
        )

    def complete_profile(
        self,
        user: User,
        *,
        first_name: str,
        last_name: str,
        phone: str,
        delivery_address: str,
        photo_url: str | None = None,
    ) -> UserPublic:
        user.first_name = first_name
        user.last_name = last_name
        user.phone = phone
        user.delivery_address = delivery_address
        if photo_url is not None:
            user.photo_url = photo_url or None
        user.profile_completed = True
        self.db.commit()
        self.db.refresh(user)
        return _user_public(user, users=self.users)

    def upsert_guide_progress(
        self,
        user: User,
        *,
        guide_key: str,
        status: str,
        version: int,
    ) -> UserPublic:
        self.users.upsert_guide_progress(
            user.id,
            guide_key,
            status=status,
            version=version,
        )
        self.db.commit()
        self.db.refresh(user)
        return _user_public(user, users=self.users)

    def change_password(
        self, user: User, *, current_password: str, new_password: str
    ) -> None:
        if not verify_password(current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        if current_password == new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from the current password",
            )
        user.hashed_password = hash_password(new_password)
        self.db.commit()
        try:
            self.email.send_password_changed(to=user.email)
        except Exception:
            logger.exception("Failed to send password-changed email to %s", user.email)

    def delete_account(self, user: User) -> None:
        if user.role == Role.ADMIN:
            from sqlalchemy import func, select

            admin_count = int(
                self.db.execute(
                    select(func.count()).select_from(User).where(User.role == Role.ADMIN)
                ).scalar_one()
            )
            if admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot delete the last admin account",
                )
        self.users.delete(user)
        self.db.commit()

    def forgot_password(self, email: str) -> None:
        user = self.users.get_by_email(email)
        # Always succeed to avoid email enumeration
        if not user:
            return
        raw = secrets.token_urlsafe(32)
        token = PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_token(raw),
            expires_at=datetime.now(UTC)
            + timedelta(hours=self.settings.password_reset_expire_hours),
        )
        self.reset_tokens.add(token)
        self.db.commit()
        reset_url = f"{self.settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
        self.email.send_password_reset(to=user.email, reset_url=reset_url)

    def reset_password(self, raw_token: str, password: str) -> None:
        record = self.reset_tokens.get_valid(_hash_token(raw_token))
        if not record:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
        user = self.users.get_by_id(record.user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
        user.hashed_password = hash_password(password)
        record.used_at = datetime.now(UTC)
        self.db.commit()
        try:
            self.email.send_password_changed(to=user.email)
        except Exception:
            logger.exception("Failed to send password-changed email to %s", user.email)

    def _get_valid_invitation(self, raw_token: str) -> Invitation:
        invitation = self.invitations.get_by_token_hash(_hash_token(raw_token))
        if not invitation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invitation not found")
        expires = invitation.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < datetime.now(UTC):
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="Invitation expired")
        if invitation.kind == "open":
            if invitation.use_count >= invitation.max_uses:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invitation already used")
        elif invitation.accepted_at is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invitation already used")
        return invitation

    def _accept_invitation(self, invitation: Invitation, user: User) -> None:
        if invitation.role_hint == Role.USER and invitation.program_id:
            if user.role != Role.USER:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        "Administrators cannot participate in programs"
                        if user.role == Role.ADMIN
                        else "Only participant accounts can join a program"
                    ),
                )
            active = self.enrollments.get_active_for_user(user.id)
            if active is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="User already has an active program enrollment",
                )
            self.enrollments.add(
                Enrollment(
                    user_id=user.id,
                    program_id=invitation.program_id,
                    status=EnrollmentStatus.ACTIVE,
                )
            )
        invitation.use_count += 1
        invitation.accepted_by_user_id = user.id
        if invitation.kind == "email":
            invitation.accepted_at = datetime.now(UTC)
        elif invitation.use_count >= invitation.max_uses:
            invitation.accepted_at = datetime.now(UTC)

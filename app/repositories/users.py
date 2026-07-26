from datetime import UTC, datetime

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.models import Enrollment, EnrollmentStatus, Invitation, PasswordResetToken, User, UserGuideProgress


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def search(self, q: str | None = None, *, limit: int = 100, offset: int = 0) -> tuple[list[User], int]:
        stmt = select(User)
        count_stmt = select(func.count()).select_from(User)
        if q:
            pattern = f"%{q.strip().lower()}%"
            filt = or_(
                func.lower(User.email).like(pattern),
                func.lower(func.coalesce(User.first_name, "")).like(pattern),
                func.lower(func.coalesce(User.last_name, "")).like(pattern),
            )
            stmt = stmt.where(filt)
            count_stmt = count_stmt.where(filt)
        total = int(self.db.execute(count_stmt).scalar_one())
        stmt = stmt.order_by(User.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.execute(stmt).scalars().all()), total

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.flush()

    def list_guide_progress(self, user_id: str) -> list[UserGuideProgress]:
        stmt = select(UserGuideProgress).where(UserGuideProgress.user_id == user_id)
        return list(self.db.execute(stmt).scalars().all())

    def get_guide_progress(self, user_id: str, guide_key: str) -> UserGuideProgress | None:
        stmt = select(UserGuideProgress).where(
            and_(
                UserGuideProgress.user_id == user_id,
                UserGuideProgress.guide_key == guide_key,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def upsert_guide_progress(
        self,
        user_id: str,
        guide_key: str,
        *,
        status: str,
        version: int,
    ) -> UserGuideProgress:
        row = self.get_guide_progress(user_id, guide_key)
        now = datetime.now(UTC)
        if row is None:
            row = UserGuideProgress(
                user_id=user_id,
                guide_key=guide_key,
                status=status,
                version=version,
                updated_at=now,
            )
            self.db.add(row)
        else:
            row.status = status
            row.version = version
            row.updated_at = now
        self.db.flush()
        return row


class InvitationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, invitation_id: str) -> Invitation | None:
        return self.db.get(Invitation, invitation_id)

    def get_by_token_hash(self, token_hash: str) -> Invitation | None:
        stmt = select(Invitation).where(Invitation.token_hash == token_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_all(self) -> list[Invitation]:
        stmt = select(Invitation).order_by(Invitation.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def add(self, invitation: Invitation) -> Invitation:
        self.db.add(invitation)
        self.db.flush()
        return invitation

    def delete(self, invitation: Invitation) -> None:
        self.db.delete(invitation)
        self.db.flush()


class EnrollmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_active_for_user(self, user_id: str) -> Enrollment | None:
        stmt: Select[tuple[Enrollment]] = select(Enrollment).where(
            and_(
                Enrollment.user_id == user_id,
                Enrollment.status == EnrollmentStatus.ACTIVE,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, enrollment: Enrollment) -> Enrollment:
        self.db.add(enrollment)
        self.db.flush()
        return enrollment


class PasswordResetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, token: PasswordResetToken) -> PasswordResetToken:
        self.db.add(token)
        self.db.flush()
        return token

    def get_valid(self, token_hash: str) -> PasswordResetToken | None:
        now = datetime.now(UTC)
        stmt = select(PasswordResetToken).where(
            and_(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.expires_at > now,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

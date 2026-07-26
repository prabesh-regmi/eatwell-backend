from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.models import Enrollment, EnrollmentStatus, User
from app.repositories.programs import ProgramRepository
from app.repositories.users import EnrollmentRepository, UserRepository
from app.schemas.users_admin import (
    AdminUserPublic,
    AdminUserSearchResult,
    AdminUserUpdate,
    EnrollUserRequest,
)
from app.services.activity import log_activity, resolve_actor_names, stamp_update


def _sponsor_display_name(sponsor: User | None) -> str | None:
    if sponsor is None:
        return None
    parts = [p for p in (sponsor.first_name, sponsor.last_name) if p]
    if parts:
        return " ".join(parts)
    return sponsor.email


def _admin_user_public(
    user: User,
    *,
    enrollments: EnrollmentRepository,
    programs: ProgramRepository,
    users: UserRepository,
    db: Session,
) -> AdminUserPublic:
    program_id: str | None = None
    program_name: str | None = None
    active = enrollments.get_active_for_user(user.id)
    if active is not None:
        program_id = active.program_id
        program = programs.get_by_id(active.program_id)
        if program is not None:
            program_name = program.name

    sponsor_client_name: str | None = None
    if user.sponsor_client_id:
        sponsor = users.get_by_id(user.sponsor_client_id)
        sponsor_client_name = _sponsor_display_name(sponsor)

    created_by_name, updated_by_name = resolve_actor_names(
        db, user.created_by_user_id, user.updated_by_user_id
    )

    return AdminUserPublic(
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
        program_id=program_id,
        program_name=program_name,
        sponsor_client_name=sponsor_client_name,
        created_at=user.created_at,
        updated_at=user.updated_at,
        created_by_user_id=user.created_by_user_id,
        updated_by_user_id=user.updated_by_user_id,
        created_by_name=created_by_name,
        updated_by_name=updated_by_name,
    )


class UsersAdminService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.enrollments = EnrollmentRepository(db)
        self.programs = ProgramRepository(db)

    def _public(self, user: User) -> AdminUserPublic:
        return _admin_user_public(
            user,
            enrollments=self.enrollments,
            programs=self.programs,
            users=self.users,
            db=self.db,
        )

    def list_users(self, q: str | None = None, *, limit: int = 100, offset: int = 0) -> AdminUserSearchResult:
        rows, total = self.users.search(q, limit=limit, offset=offset)
        items = [self._public(u) for u in rows]
        return AdminUserSearchResult(items=items, total=total)

    def _replace_enrollment(self, user: User, program_id: str | None) -> None:
        if user.role != Role.USER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only USER accounts can be enrolled in a program",
            )
        active = self.enrollments.get_active_for_user(user.id)
        if active is not None:
            active.status = EnrollmentStatus.ENDED
            self.db.flush()
        if program_id is None:
            return
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        self.enrollments.add(
            Enrollment(
                user_id=user.id,
                program_id=program.id,
                status=EnrollmentStatus.ACTIVE,
            )
        )

    def update_user(self, user_id: str, body: AdminUserUpdate, actor: User) -> AdminUserPublic:
        user = self.users.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        data = body.model_dump(exclude_unset=True)
        if "sponsor_client_id" in data:
            sponsor_id = data["sponsor_client_id"]
            if sponsor_id is not None:
                sponsor = self.users.get_by_id(sponsor_id)
                if not sponsor or sponsor.role != Role.CLIENT:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="sponsor_client_id must reference a CLIENT user",
                    )
            user.sponsor_client_id = sponsor_id
        if "role" in data and data["role"] is not None:
            user.role = data["role"]
        if "program_id" in data:
            self._replace_enrollment(user, data["program_id"])
        stamp_update(user, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update",
            entity_type="user",
            entity_id=user.id,
            summary=f"Updated user {user.email}",
            meta={"fields": list(data.keys())},
        )
        self.db.commit()
        self.db.refresh(user)
        return self._public(user)

    def enroll(self, user_id: str, body: EnrollUserRequest, actor: User) -> AdminUserPublic:
        user = self.users.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if user.role != Role.USER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only USER accounts can be enrolled in a program",
            )
        program = self.programs.get_by_id(body.program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        active = self.enrollments.get_active_for_user(user.id)
        if active is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User already has an active program enrollment",
            )
        self.enrollments.add(
            Enrollment(
                user_id=user.id,
                program_id=program.id,
                status=EnrollmentStatus.ACTIVE,
            )
        )
        stamp_update(user, actor)
        log_activity(
            self.db,
            actor=actor,
            action="enroll",
            entity_type="user",
            entity_id=user.id,
            summary=f"Enrolled {user.email} in program “{program.name}”",
            meta={"program_id": program.id},
        )
        self.db.commit()
        self.db.refresh(user)
        return self._public(user)

    def delete_user(self, user_id: str, actor: User, *, commit: bool = True) -> None:
        user = self.users.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if user.id == actor.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot delete your own account from admin users",
            )
        email = user.email
        eid = user.id
        log_activity(
            self.db,
            actor=actor,
            action="delete",
            entity_type="user",
            entity_id=eid,
            summary=f"Deleted user {email}",
        )
        self.users.delete(user)
        if commit:
            self.db.commit()

    def delete_users(self, user_ids: list[str], actor: User) -> int:
        # Deduplicate while preserving order
        seen: set[str] = set()
        ids: list[str] = []
        for uid in user_ids:
            if uid and uid not in seen:
                seen.add(uid)
                ids.append(uid)
        if not ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No users selected")
        if actor.id in ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bulk delete cannot include your own account. Remove yourself from the selection and try again.",
            )
        deleted = 0
        for uid in ids:
            self.delete_user(uid, actor, commit=False)
            deleted += 1
        self.db.commit()
        return deleted

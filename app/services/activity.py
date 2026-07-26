from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import ActivityLog, User
from app.models.entities import utcnow


def user_display_name(user: User | None) -> str | None:
    if user is None:
        return None
    parts = [p for p in (user.first_name, user.last_name) if p]
    if parts:
        return " ".join(parts)
    return user.email


def resolve_actor_names(
    db: Session,
    created_by_user_id: str | None,
    updated_by_user_id: str | None,
) -> tuple[str | None, str | None]:
    ids = {i for i in (created_by_user_id, updated_by_user_id) if i}
    if not ids:
        return None, None
    users = {
        u.id: u
        for u in db.query(User).filter(User.id.in_(ids)).all()
    }
    return (
        user_display_name(users.get(created_by_user_id)) if created_by_user_id else None,
        user_display_name(users.get(updated_by_user_id)) if updated_by_user_id else None,
    )


def stamp_create(entity: Any, actor: User) -> None:
    entity.created_by_user_id = actor.id
    entity.updated_by_user_id = actor.id


def stamp_update(entity: Any, actor: User) -> None:
    entity.updated_by_user_id = actor.id
    if hasattr(entity, "updated_at"):
        entity.updated_at = utcnow()


def log_activity(
    db: Session,
    *,
    actor: User | None,
    action: str,
    entity_type: str,
    entity_id: str,
    summary: str | None = None,
    meta: dict[str, Any] | None = None,
) -> None:
    db.add(
        ActivityLog(
            actor_user_id=actor.id if actor else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            summary=summary,
            meta=meta,
        )
    )

from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models import User
from scripts.migrate_firestore.common import admin_id
from scripts.migrate_firestore.id_map import IdMap

logger = logging.getLogger(__name__)

_ROLE_MAP = {
    "admin": Role.ADMIN,
    "client": Role.CLIENT,
    "user": Role.USER,
    "": Role.USER,
}


def _map_role(raw: object) -> Role:
    key = str(raw or "").strip().lower()
    return _ROLE_MAP.get(key, Role.USER)


def seed_users(db: Session, rows: list[dict], ids: IdMap) -> int:
    """Two-pass: allocate all IDs, create clients first, then remaining users."""
    for row in rows:
        old_id = row.get("id")
        if old_id:
            ids.ensure("user", old_id)

    # Clients first so sponsor FKs resolve
    ordered = sorted(
        rows,
        key=lambda r: 0 if _map_role(r.get("role")) == Role.CLIENT else 1,
    )
    created = 0
    for row in ordered:
        old_id = row.get("id")
        email = (row.get("email") or "").strip().lower()
        if not old_id or not email:
            continue
        new_id = ids.ensure("user", old_id)
        if db.get(User, new_id):
            continue
        # Avoid colliding with bootstrap admin email
        if email == "admin@example.com":
            logger.warning("Skip exported user with admin@example.com (%s)", old_id)
            continue
        existing_email = db.query(User).filter(User.email == email).first()
        if existing_email:
            # Reuse existing account for FK integrity (program clients, sponsors).
            ids.bind("user", old_id, existing_email.id)
            logger.warning(
                "Map old user %s (%s) → existing %s",
                old_id,
                email,
                existing_email.id,
            )
            continue

        sponsor_old = row.get("client") or None
        sponsor_new = ids.get("user", sponsor_old) if sponsor_old else None
        if sponsor_old and not sponsor_new:
            logger.warning("Orphan client ref %s for user %s — setting null", sponsor_old, email)
            sponsor_new = None
        if sponsor_new and not db.get(User, sponsor_new):
            # Sponsor not created yet (shouldn't happen after client-first sort) — null out
            sponsor_new = None

        provider = (str(row.get("provider") or "password")).strip().lower() or "password"

        user = User(
            id=new_id,
            email=email,
            hashed_password=hash_password(secrets.token_urlsafe(32)),
            role=_map_role(row.get("role")),
            first_name=(row.get("firstname") or None),
            last_name=(row.get("lastname") or None),
            phone=(row.get("phone") or None),
            delivery_address=(row.get("deliveryAddress") or None),
            times_visited=int(row.get("timesVisited") or 0),
            sponsor_client_id=sponsor_new,
            profile_completed=False,
            provider=provider,
            creation_source="MIGRATED",
            created_by_user_id=admin_id(),
            updated_by_user_id=admin_id(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(user)
        created += 1
    db.flush()
    logger.info("Users created: %s", created)
    return created

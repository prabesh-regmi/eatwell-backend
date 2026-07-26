from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Skill
from scripts.migrate_firestore.assets import AssetStore
from scripts.migrate_firestore.common import admin_id, ms_to_dt
from scripts.migrate_firestore.id_map import IdMap

logger = logging.getLogger(__name__)


def seed_skills(db: Session, rows: list[dict], ids: IdMap, assets: AssetStore) -> int:
    created = 0
    for row in rows:
        old_id = row.get("id") or row.get("skillID")
        if not old_id:
            continue
        new_id = ids.ensure("skill", old_id)
        existing = db.get(Skill, new_id)
        if existing:
            continue

        image_key: str | None = None
        # Prefer storage-export {id}.jpg / {id}_skill.jpg
        for candidate in (f"{old_id}.jpg", f"{old_id}_skill.jpg", f"{old_id}.png"):
            stored = assets.copy_named(candidate)
            if stored:
                image_key = stored.storage_key
                break
        if not image_key:
            images = row.get("images") or []
            if images:
                stored = assets.resolve_image(
                    data_uri=images[0] if isinstance(images[0], str) else None,
                    fallback_basename=f"{old_id}_skill",
                )
                if stored:
                    image_key = stored.storage_key

        uploaded = ms_to_dt(row.get("dateUploaded")) or datetime.now(UTC)
        skill = Skill(
            id=new_id,
            name=(row.get("skillName") or "Untitled skill").strip(),
            vimeo_id=(str(row["url"]).strip() if row.get("url") else None) or None,
            description=None,
            image_key=image_key,
            created_by_user_id=admin_id(),
            updated_by_user_id=admin_id(),
            created_at=uploaded,
            updated_at=uploaded,
        )
        db.add(skill)
        created += 1
    db.flush()
    logger.info("Skills created: %s", created)
    return created

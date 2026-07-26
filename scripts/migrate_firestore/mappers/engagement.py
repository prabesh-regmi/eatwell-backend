from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Favorite, Note, Rating
from scripts.migrate_firestore.id_map import IdMap

logger = logging.getLogger(__name__)


def seed_engagement(db: Session, user_rows: list[dict], ids: IdMap) -> dict[str, int]:
    favs = ratings = notes = 0
    for row in user_rows:
        old_user = row.get("id")
        if not old_user:
            continue
        user_new = ids.get("user", old_user)
        if not user_new:
            continue

        for old_rid in row.get("favoriteRecipes") or []:
            recipe_new = ids.get("recipe", old_rid)
            if not recipe_new:
                continue
            exists = (
                db.query(Favorite)
                .filter_by(user_id=user_new, target_type="recipe", target_id=recipe_new)
                .first()
            )
            if exists:
                continue
            db.add(
                Favorite(
                    user_id=user_new,
                    target_type="recipe",
                    target_id=recipe_new,
                    created_at=datetime.now(UTC),
                )
            )
            favs += 1

        for old_sid in row.get("favoriteSkills") or []:
            skill_new = ids.get("skill", old_sid)
            if not skill_new:
                continue
            exists = (
                db.query(Favorite)
                .filter_by(user_id=user_new, target_type="skill", target_id=skill_new)
                .first()
            )
            if exists:
                continue
            db.add(
                Favorite(
                    user_id=user_new,
                    target_type="skill",
                    target_id=skill_new,
                    created_at=datetime.now(UTC),
                )
            )
            favs += 1

        for old_tid in row.get("favoriteTips") or []:
            tip_new = ids.get("tip", old_tid)
            if not tip_new:
                continue
            exists = (
                db.query(Favorite)
                .filter_by(user_id=user_new, target_type="tip", target_id=tip_new)
                .first()
            )
            if exists:
                continue
            db.add(
                Favorite(
                    user_id=user_new,
                    target_type="tip",
                    target_id=tip_new,
                    created_at=datetime.now(UTC),
                )
            )
            favs += 1

        for old_rid, stars in (row.get("ratings") or {}).items():
            recipe_new = ids.get("recipe", old_rid)
            if not recipe_new:
                continue
            try:
                value = float(stars)
            except (TypeError, ValueError):
                continue
            if value <= 0:
                continue
            exists = (
                db.query(Rating).filter_by(user_id=user_new, recipe_id=recipe_new).first()
            )
            if exists:
                continue
            now = datetime.now(UTC)
            db.add(
                Rating(
                    user_id=user_new,
                    recipe_id=recipe_new,
                    stars=value,
                    created_at=now,
                    updated_at=now,
                )
            )
            ratings += 1

        for old_rid, bodies in (row.get("notes") or {}).items():
            recipe_new = ids.get("recipe", old_rid)
            if not recipe_new:
                continue
            if isinstance(bodies, str):
                bodies = [bodies]
            if not isinstance(bodies, list):
                continue
            for body in bodies:
                text = str(body or "").strip()
                if not text:
                    continue
                exists = (
                    db.query(Note)
                    .filter_by(user_id=user_new, recipe_id=recipe_new, body=text)
                    .first()
                )
                if exists:
                    continue
                now = datetime.now(UTC)
                db.add(
                    Note(
                        user_id=user_new,
                        recipe_id=recipe_new,
                        body=text,
                        created_at=now,
                        updated_at=now,
                    )
                )
                notes += 1

    db.flush()
    logger.info("Engagement: favorites=%s ratings=%s notes=%s", favs, ratings, notes)
    return {"favorites": favs, "ratings": ratings, "notes": notes}

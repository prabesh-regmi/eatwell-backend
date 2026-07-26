from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Recipe, RecipeAsset
from scripts.migrate_firestore.assets import AssetStore
from scripts.migrate_firestore.common import admin_id, ms_to_dt
from scripts.migrate_firestore.id_map import IdMap

logger = logging.getLogger(__name__)


def seed_recipes(db: Session, rows: list[dict], ids: IdMap, assets: AssetStore) -> int:
    created = 0
    for row in rows:
        old_id = row.get("id")
        if not old_id:
            continue
        new_id = ids.ensure("recipe", old_id)
        if db.get(Recipe, new_id):
            continue

        uploaded = ms_to_dt(row.get("dateUploaded")) or datetime.now(UTC)
        deleted = int(row.get("deleteStatus") or 0) == 1
        vimeo = (str(row.get("videoRecipe") or "").strip()) or None

        recipe = Recipe(
            id=new_id,
            name=(row.get("nameOfDish") or "Untitled recipe").strip(),
            description=row.get("description") or None,
            ingredients=row.get("descriptionIngredients") or None,
            allergens=row.get("recipeAllergens") or None,
            recipe_fact=row.get("recipeFact") or None,
            vimeo_id=vimeo,
            survey_url=(row.get("surveyURL") or None),
            skill_id=None,
            tip_id=None,
            avg_rating=float(row.get("avgRating") or 0),
            num_ratings=int(row.get("numRatings") or 0),
            num_favorites=int(row.get("numFavorites") or 0),
            is_protected=False,
            deleted_at=datetime.now(UTC) if deleted else None,
            deleted_by_user_id=admin_id() if deleted else None,
            created_by_user_id=admin_id(),
            updated_by_user_id=admin_id(),
            created_at=uploaded,
            updated_at=uploaded,
        )
        db.add(recipe)
        db.flush()

        sort = 0
        for img in row.get("images") or []:
            if not img:
                continue
            if isinstance(img, str) and img.startswith("data:"):
                stored = assets.from_base64(img, f"{old_id}_cover_{sort}")
            else:
                stored = assets.resolve_image(
                    filename=str(img),
                    fallback_basename=f"{old_id}_cover_{sort}",
                )
            if not stored:
                continue
            db.add(
                RecipeAsset(
                    recipe_id=new_id,
                    storage_key=stored.storage_key,
                    kind="COVER",
                    sort_order=sort,
                    content_type=stored.content_type,
                )
            )
            sort += 1

        sort = 0
        for name in row.get("recipeImgs") or []:
            if not name:
                continue
            stored = assets.copy_named(str(name))
            if not stored:
                continue
            db.add(
                RecipeAsset(
                    recipe_id=new_id,
                    storage_key=stored.storage_key,
                    kind="INSTRUCTION",
                    sort_order=sort,
                    content_type=stored.content_type,
                )
            )
            sort += 1

        sort = 0
        for name in row.get("nutritionalImgs") or []:
            if not name:
                continue
            stored = assets.copy_named(str(name))
            if not stored:
                continue
            db.add(
                RecipeAsset(
                    recipe_id=new_id,
                    storage_key=stored.storage_key,
                    kind="NUTRITION",
                    sort_order=sort,
                    content_type=stored.content_type,
                )
            )
            sort += 1

        created += 1
    db.flush()
    logger.info("Recipes created: %s", created)
    return created

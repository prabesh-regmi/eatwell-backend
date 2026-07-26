from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Recipe, Skill, Tip, User
from app.repositories.content import SkillRepository, TipRepository
from app.repositories.recipes import RecipeRepository
from app.schemas.trash import (
    TRASH_RETENTION_DAYS,
    TrashDeleter,
    TrashItem,
    TrashItemRef,
    TrashItemType,
    TrashListResponse,
)
from app.services.activity import log_activity, user_display_name
from app.storage import get_storage

logger = logging.getLogger(__name__)


class TrashService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.recipes = RecipeRepository(db)
        self.skills = SkillRepository(db)
        self.tips = TipRepository(db)

    def _recipe_thumb_key(self, recipe: Recipe) -> str | None:
        covers = [a for a in (recipe.assets or []) if a.kind == "COVER"]
        if covers:
            return covers[0].storage_key
        return None

    def _recipe_to_trash_item(self, recipe: Recipe) -> TrashItem:
        deleted_by_name = None
        if recipe.deleted_by_user_id:
            u = self.db.get(User, recipe.deleted_by_user_id)
            deleted_by_name = user_display_name(u) if u else None
        return TrashItem(
            type="recipe",
            id=recipe.id,
            name=recipe.name,
            thumb_key=self._recipe_thumb_key(recipe),
            deleted_at=recipe.deleted_at,  # type: ignore[arg-type]
            deleted_by_user_id=recipe.deleted_by_user_id,
            deleted_by_name=deleted_by_name,
            is_protected=recipe.is_protected,
        )

    def _skill_to_trash_item(self, skill: Skill) -> TrashItem:
        deleted_by_name = None
        if skill.deleted_by_user_id:
            u = self.db.get(User, skill.deleted_by_user_id)
            deleted_by_name = user_display_name(u) if u else None
        return TrashItem(
            type="skill",
            id=skill.id,
            name=skill.name,
            thumb_key=skill.image_key,
            deleted_at=skill.deleted_at,  # type: ignore[arg-type]
            deleted_by_user_id=skill.deleted_by_user_id,
            deleted_by_name=deleted_by_name,
        )

    def _tip_to_trash_item(self, tip: Tip) -> TrashItem:
        deleted_by_name = None
        if tip.deleted_by_user_id:
            u = self.db.get(User, tip.deleted_by_user_id)
            deleted_by_name = user_display_name(u) if u else None
        return TrashItem(
            type="tip",
            id=tip.id,
            name=tip.name,
            thumb_key=tip.image_key,
            deleted_at=tip.deleted_at,  # type: ignore[arg-type]
            deleted_by_user_id=tip.deleted_by_user_id,
            deleted_by_name=deleted_by_name,
        )

    def list_trash(
        self,
        *,
        type_filter: TrashItemType | None = None,
        deleted_by: str | None = None,
        q: str | None = None,
    ) -> TrashListResponse:
        items: list[TrashItem] = []

        if type_filter in (None, "recipe"):
            for r in self.recipes.list_deleted():
                items.append(self._recipe_to_trash_item(r))

        if type_filter in (None, "skill"):
            for s in self.skills.list_deleted():
                items.append(self._skill_to_trash_item(s))

        if type_filter in (None, "tip"):
            for t in self.tips.list_deleted():
                items.append(self._tip_to_trash_item(t))

        if q:
            q_lower = q.lower()
            items = [i for i in items if q_lower in i.name.lower()]

        items.sort(key=lambda i: i.deleted_at, reverse=True)

        # Deleters for the combobox: users who deleted items matching type/q
        # (before deleted_by filter), so options stay stable while filtering.
        deleter_source = items
        if deleted_by:
            items = [i for i in items if i.deleted_by_user_id == deleted_by]

        deleter_ids = {i.deleted_by_user_id for i in deleter_source if i.deleted_by_user_id}
        deleters: list[TrashDeleter] = []
        if deleter_ids:
            users = self.db.query(User).filter(User.id.in_(deleter_ids)).all()
            for u in users:
                deleters.append(TrashDeleter(
                    id=u.id,
                    name=user_display_name(u) or u.email,
                    email=u.email,
                ))

        return TrashListResponse(items=items, deleters=deleters)

    def get_item(self, item_type: TrashItemType, item_id: str) -> TrashDetail:
        from app.schemas.trash import TrashDetail
        from app.services.content import SkillService, TipService
        from app.services.recipes import RecipeService

        if item_type == "recipe":
            recipe = self.recipes.get_by_id(item_id)
            if not recipe or recipe.deleted_at is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found in trash")
            base = self._recipe_to_trash_item(recipe)
            public = RecipeService(self.db)._to_public(recipe)
            return TrashDetail(
                **base.model_dump(exclude={"purge_after"}),
                description=public.description,
                vimeo_id=public.vimeo_id,
                ingredients=public.ingredients,
                allergens=public.allergens,
                recipe_fact=public.recipe_fact,
                survey_url=public.survey_url,
                avg_rating=public.avg_rating,
                num_ratings=public.num_ratings,
                num_favorites=public.num_favorites,
                created_at=public.created_at,
                updated_at=public.updated_at,
                created_by_name=public.created_by_name,
                updated_by_name=public.updated_by_name,
                assets=[a.model_dump() for a in (public.assets or [])],
                recipe=public,
            )
        if item_type == "skill":
            skill = self.skills.get_by_id(item_id)
            if not skill or skill.deleted_at is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found in trash")
            base = self._skill_to_trash_item(skill)
            public = SkillService(self.db)._to_public(skill)
            return TrashDetail(
                **base.model_dump(exclude={"purge_after"}),
                description=public.description,
                vimeo_id=public.vimeo_id,
                image_key=public.image_key,
                created_at=public.created_at,
                updated_at=public.updated_at,
                created_by_name=public.created_by_name,
                updated_by_name=public.updated_by_name,
                skill=public,
            )
        if item_type == "tip":
            tip = self.tips.get_by_id(item_id)
            if not tip or tip.deleted_at is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found in trash")
            base = self._tip_to_trash_item(tip)
            public = TipService(self.db)._to_public(tip)
            return TrashDetail(
                **base.model_dump(exclude={"purge_after"}),
                description=public.description,
                vimeo_id=public.vimeo_id,
                image_key=public.image_key,
                created_at=public.created_at,
                updated_at=public.updated_at,
                created_by_name=public.created_by_name,
                updated_by_name=public.updated_by_name,
                tip=public,
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid type")

    def restore_many(self, items: list[TrashItemRef], actor: User) -> list[TrashItem]:
        restored: list[TrashItem] = []
        for ref in items:
            restored.append(self._restore_one(ref.type, ref.id, actor))
        self.db.commit()
        return restored

    def _restore_one(self, item_type: TrashItemType, item_id: str, actor: User) -> TrashItem:
        if item_type == "recipe":
            return self._restore_recipe(item_id, actor)
        elif item_type == "skill":
            return self._restore_skill(item_id, actor)
        elif item_type == "tip":
            return self._restore_tip(item_id, actor)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid type")

    def _restore_recipe(self, recipe_id: str, actor: User) -> TrashItem:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe or recipe.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found in trash")
        conflict = self.recipes.get_active_by_name(recipe.name)
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An active recipe named \u201c{recipe.name}\u201d already exists",
            )
        item = self._recipe_to_trash_item(recipe)
        recipe.deleted_at = None
        recipe.deleted_by_user_id = None
        from app.services.activity import stamp_update
        stamp_update(recipe, actor)
        log_activity(self.db, actor=actor, action="restore", entity_type="recipe", entity_id=recipe.id,
                     summary=f"Restored recipe \u201c{recipe.name}\u201d from trash")
        return item

    def _restore_skill(self, skill_id: str, actor: User) -> TrashItem:
        skill = self.skills.get_by_id(skill_id)
        if not skill or skill.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found in trash")
        item = self._skill_to_trash_item(skill)
        skill.deleted_at = None
        skill.deleted_by_user_id = None
        from app.services.activity import stamp_update
        stamp_update(skill, actor)
        log_activity(self.db, actor=actor, action="restore", entity_type="skill", entity_id=skill.id,
                     summary=f"Restored skill \u201c{skill.name}\u201d from trash")
        return item

    def _restore_tip(self, tip_id: str, actor: User) -> TrashItem:
        tip = self.tips.get_by_id(tip_id)
        if not tip or tip.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found in trash")
        item = self._tip_to_trash_item(tip)
        tip.deleted_at = None
        tip.deleted_by_user_id = None
        from app.services.activity import stamp_update
        stamp_update(tip, actor)
        log_activity(self.db, actor=actor, action="restore", entity_type="tip", entity_id=tip.id,
                     summary=f"Restored tip \u201c{tip.name}\u201d from trash")
        return item

    def hard_delete_item(self, item_type: TrashItemType, item_id: str, actor: User) -> None:
        if item_type == "recipe":
            recipe = self.recipes.get_by_id(item_id)
            if not recipe:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
            if recipe.is_protected:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                    detail="Protected recipe cannot be permanently deleted")
            log_activity(self.db, actor=actor, action="hard_delete", entity_type="recipe",
                         entity_id=item_id, summary=f"Permanently deleted recipe \u201c{recipe.name}\u201d")
            self.recipes.delete(recipe)
        elif item_type == "skill":
            skill = self.skills.get_by_id(item_id)
            if not skill:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
            log_activity(self.db, actor=actor, action="hard_delete", entity_type="skill",
                         entity_id=item_id, summary=f"Permanently deleted skill \u201c{skill.name}\u201d")
            self.skills.delete(skill)
        elif item_type == "tip":
            tip = self.tips.get_by_id(item_id)
            if not tip:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
            log_activity(self.db, actor=actor, action="hard_delete", entity_type="tip",
                         entity_id=item_id, summary=f"Permanently deleted tip \u201c{tip.name}\u201d")
            self.tips.delete(tip)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid type")
        self.db.commit()

    @staticmethod
    def _ensure_aware(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt

    def purge_expired(self) -> int:
        cutoff = datetime.now(UTC) - timedelta(days=TRASH_RETENTION_DAYS)
        purged = 0

        for recipe in self.recipes.list_deleted():
            if recipe.deleted_at and self._ensure_aware(recipe.deleted_at) <= cutoff and not recipe.is_protected:
                self.recipes.delete(recipe)
                purged += 1

        for skill in self.skills.list_deleted():
            if skill.deleted_at and self._ensure_aware(skill.deleted_at) <= cutoff:
                self.skills.delete(skill)
                purged += 1

        for tip in self.tips.list_deleted():
            if tip.deleted_at and self._ensure_aware(tip.deleted_at) <= cutoff:
                self.tips.delete(tip)
                purged += 1

        if purged:
            self.db.commit()
            logger.info("Purged %d expired trash items", purged)
        return purged

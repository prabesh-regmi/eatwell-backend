from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import Permission, has_permission
from app.models import Recipe, RecipeAsset, User
from app.repositories.programs import ProgramRepository
from app.repositories.recipes import RecipeRepository
from app.repositories.users import EnrollmentRepository
from app.schemas.recipes import (
    RecipeAssetInput,
    RecipeAssetPublic,
    RecipeAssetReplace,
    RecipeCreate,
    RecipePublic,
    RecipeUpdate,
)
from app.services.activity import log_activity, resolve_actor_names, stamp_create, stamp_update
from app.services.domain.weeks import current_week_index, is_program_recipe_visible_for_user
from app.storage import get_storage


class RecipeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.recipes = RecipeRepository(db)
        self.programs = ProgramRepository(db)
        self.enrollments = EnrollmentRepository(db)

    def _resolve_deleted_by_name(self, deleted_by_user_id: str | None) -> str | None:
        if not deleted_by_user_id:
            return None
        user = self.db.get(User, deleted_by_user_id)
        if not user:
            return None
        from app.services.activity import user_display_name
        return user_display_name(user)

    def _to_public(
        self,
        recipe: Recipe,
        *,
        week: int | None = None,
        program_id: str | None = None,
    ) -> RecipePublic:
        storage = get_storage()
        assets = sorted(recipe.assets or [], key=lambda a: a.sort_order)
        public_assets = [
            RecipeAssetPublic(
                id=a.id,
                storage_key=a.storage_key,
                kind=a.kind,
                sort_order=a.sort_order,
                content_type=a.content_type,
                url=storage.public_url(a.storage_key),
            )
            for a in assets
        ]
        created_by_name, updated_by_name = resolve_actor_names(
            self.db, recipe.created_by_user_id, recipe.updated_by_user_id
        )
        data = RecipePublic.model_validate(recipe)
        return data.model_copy(
            update={
                "week": week,
                "program_id": program_id,
                "assets": public_assets,
                "created_by_name": created_by_name,
                "updated_by_name": updated_by_name,
                "deleted_by_name": self._resolve_deleted_by_name(recipe.deleted_by_user_id),
            }
        )

    def _replace_assets(self, recipe: Recipe, assets: list[RecipeAssetInput]) -> None:
        for existing in list(recipe.assets or []):
            self.db.delete(existing)
        self.db.flush()
        for item in assets:
            self.db.add(
                RecipeAsset(
                    recipe_id=recipe.id,
                    storage_key=item.storage_key,
                    kind=item.kind,
                    sort_order=item.sort_order,
                    content_type=item.content_type,
                )
            )
        self.db.flush()

    def list_for_user(self, user: User, *, scope: str | None = None) -> list[RecipePublic]:
        normalized = (scope or "mine").lower()
        if normalized == "trash":
            if not has_permission(user.role, Permission.ADMIN_TRASH):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
            return [self._to_public(r) for r in self.recipes.list_deleted()]

        if normalized in {"catalog", "all"}:
            if not has_permission(user.role, Permission.RECIPES_READ_CATALOG):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
            return [self._to_public(r) for r in self.recipes.list_active()]

        if normalized not in {"mine", "visible"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid scope")

        if has_permission(user.role, Permission.RECIPES_READ_CATALOG):
            return [self._to_public(r) for r in self.recipes.list_active()]

        if has_permission(user.role, Permission.RECIPES_READ_PROGRAM_FULL):
            return self._list_for_client(user)

        if has_permission(user.role, Permission.RECIPES_READ_WEEK_GATED):
            return self._list_for_participant(user)

        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    def _list_for_participant(self, user: User) -> list[RecipePublic]:
        enrollment = self.enrollments.get_active_for_user(user.id)
        if not enrollment:
            return []
        program = self.programs.get_by_id(enrollment.program_id)
        if not program:
            return []
        week_now = current_week_index(enrollment.joined_at, program.number_of_weeks)
        program_recipes = self.programs.list_program_recipes(program.id)
        visible_ids = [
            pr.recipe_id
            for pr in program_recipes
            if is_program_recipe_visible_for_user(pr.week, week_now)
        ]
        recipes_by_id = {r.id: r for r in self.recipes.list_by_ids(visible_ids)}
        result: list[RecipePublic] = []
        for pr in program_recipes:
            recipe = recipes_by_id.get(pr.recipe_id)
            if recipe is None:
                continue
            if not is_program_recipe_visible_for_user(pr.week, week_now):
                continue
            result.append(self._to_public(recipe, week=pr.week, program_id=program.id))
        return result

    def _list_for_client(self, user: User) -> list[RecipePublic]:
        programs = self.programs.list_programs_for_client(user.id)
        result: list[RecipePublic] = []
        seen: set[str] = set()
        for program in programs:
            for pr in self.programs.list_program_recipes(program.id):
                if pr.recipe_id in seen:
                    continue
                recipe = self.recipes.get_by_id(pr.recipe_id)
                if not recipe or recipe.deleted_at is not None:
                    continue
                seen.add(pr.recipe_id)
                result.append(self._to_public(recipe, week=pr.week, program_id=program.id))
        result.sort(key=lambda r: (r.program_id or "", r.week if r.week is not None else 999, r.name))
        return result

    def get(self, recipe_id: str, *, include_deleted: bool = False) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        if recipe.deleted_at is not None and not include_deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        return self._to_public(recipe)

    def create(self, body: RecipeCreate, actor: User) -> RecipePublic:
        name = " ".join(body.name.split())
        if self.recipes.get_active_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Recipe name already exists"
            )
        recipe = Recipe(
            name=name,
            description=body.description,
            ingredients=body.ingredients,
            allergens=body.allergens,
            recipe_fact=body.recipe_fact,
            vimeo_id=body.vimeo_id,
            survey_url=body.survey_url,
            skill_id=body.skill_id,
            tip_id=body.tip_id,
            is_protected=body.is_protected,
        )
        stamp_create(recipe, actor)
        self.recipes.add(recipe)
        if body.assets is not None:
            self._replace_assets(recipe, body.assets)
        log_activity(
            self.db,
            actor=actor,
            action="create",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Created recipe “{recipe.name}”",
        )
        self.db.commit()
        recipe = self.recipes.get_by_id(recipe.id) or recipe
        return self._to_public(recipe)

    def update(self, recipe_id: str, body: RecipeUpdate, actor: User) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        data = body.model_dump(exclude_unset=True)
        assets = data.pop("assets", None)
        if "name" in data and data["name"] is not None:
            name = " ".join(data["name"].split())
            existing = self.recipes.get_active_by_name(name)
            if existing and existing.id != recipe.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail="Recipe name already exists"
                )
            data["name"] = name
        changed = list(data.keys())
        if "assets" in body.model_fields_set:
            changed.append("assets")
        for key, value in data.items():
            setattr(recipe, key, value)
        if "assets" in body.model_fields_set:
            self._replace_assets(recipe, assets or [])
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Updated recipe “{recipe.name}”",
            meta={"fields": changed},
        )
        self.db.commit()
        recipe = self.recipes.get_by_id(recipe.id) or recipe
        return self._to_public(recipe)

    def add_asset(self, recipe_id: str, body: RecipeAssetInput, actor: User) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        kind = body.kind.strip().upper()
        if kind not in {"COVER", "INSTRUCTION", "NUTRITION"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid asset kind")
        existing = [a for a in (recipe.assets or []) if a.kind == kind]
        next_order = max((a.sort_order for a in existing), default=-1) + 1
        self.db.add(
            RecipeAsset(
                recipe_id=recipe.id,
                storage_key=body.storage_key,
                kind=kind,
                sort_order=body.sort_order if body.sort_order else next_order,
                content_type=body.content_type,
            )
        )
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="asset_add",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Added {kind.lower()} asset to “{recipe.name}”",
            meta={"kind": kind},
        )
        self.db.commit()
        recipe = self.recipes.get_by_id(recipe.id) or recipe
        return self._to_public(recipe)

    def replace_asset(
        self, recipe_id: str, asset_id: str, body: RecipeAssetReplace, actor: User
    ) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        asset = next((a for a in (recipe.assets or []) if a.id == asset_id), None)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        asset.storage_key = body.storage_key
        asset.content_type = body.content_type
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="asset_replace",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Replaced {asset.kind.lower()} image on “{recipe.name}”",
            meta={"kind": asset.kind, "asset_id": asset_id},
        )
        self.db.commit()
        recipe = self.recipes.get_by_id(recipe.id) or recipe
        return self._to_public(recipe)

    def delete_asset(self, recipe_id: str, asset_id: str, actor: User) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        asset = next((a for a in (recipe.assets or []) if a.id == asset_id), None)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        kind = asset.kind
        self.db.delete(asset)
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="asset_delete",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Deleted {kind.lower()} image from “{recipe.name}”",
            meta={"kind": kind, "asset_id": asset_id},
        )
        self.db.commit()
        recipe = self.recipes.get_by_id(recipe.id) or recipe
        return self._to_public(recipe)

    def soft_delete(self, recipe_id: str, actor: User) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        if recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Recipe already deleted")
        recipe.deleted_at = datetime.now(UTC)
        recipe.deleted_by_user_id = actor.id
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="soft_delete",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Moved recipe “{recipe.name}” to trash",
        )
        self.db.commit()
        self.db.refresh(recipe)
        return self._to_public(recipe)

    def restore(self, recipe_id: str, actor: User) -> RecipePublic:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        if recipe.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Recipe is not deleted")
        conflict = self.recipes.get_active_by_name(recipe.name)
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An active recipe with this name already exists",
            )
        recipe.deleted_at = None
        recipe.deleted_by_user_id = None
        stamp_update(recipe, actor)
        log_activity(
            self.db,
            actor=actor,
            action="restore",
            entity_type="recipe",
            entity_id=recipe.id,
            summary=f"Restored recipe “{recipe.name}” from trash",
        )
        self.db.commit()
        self.db.refresh(recipe)
        return self._to_public(recipe)

    def hard_delete(self, recipe_id: str, actor: User) -> None:
        recipe = self.recipes.get_by_id(recipe_id)
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        if recipe.is_protected:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Protected recipe cannot be permanently deleted",
            )
        name = recipe.name
        eid = recipe.id
        log_activity(
            self.db,
            actor=actor,
            action="hard_delete",
            entity_type="recipe",
            entity_id=eid,
            summary=f"Permanently deleted recipe “{name}”",
        )
        self.recipes.delete(recipe)
        self.db.commit()

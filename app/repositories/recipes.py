from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Recipe


class RecipeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, recipe_id: str) -> Recipe | None:
        stmt = (
            select(Recipe)
            .where(Recipe.id == recipe_id)
            .options(selectinload(Recipe.assets))
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_active_by_name(self, name: str) -> Recipe | None:
        normalized = " ".join(name.split()).lower()
        rows = list(
            self.db.execute(
                select(Recipe)
                .where(Recipe.deleted_at.is_(None))
                .options(selectinload(Recipe.assets))
            ).scalars()
        )
        for row in rows:
            if " ".join(row.name.split()).lower() == normalized:
                return row
        return None

    def list_active(self) -> list[Recipe]:
        stmt = (
            select(Recipe)
            .where(Recipe.deleted_at.is_(None))
            .options(selectinload(Recipe.assets))
            .order_by(Recipe.updated_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_deleted(self) -> list[Recipe]:
        stmt = (
            select(Recipe)
            .where(Recipe.deleted_at.is_not(None))
            .options(selectinload(Recipe.assets))
            .order_by(Recipe.deleted_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_by_ids(self, recipe_ids: list[str]) -> list[Recipe]:
        if not recipe_ids:
            return []
        stmt = (
            select(Recipe)
            .where(
                Recipe.id.in_(recipe_ids),
                Recipe.deleted_at.is_(None),
            )
            .options(selectinload(Recipe.assets))
        )
        return list(self.db.execute(stmt).scalars().all())

    def add(self, recipe: Recipe) -> Recipe:
        self.db.add(recipe)
        self.db.flush()
        return recipe

    def delete(self, recipe: Recipe) -> None:
        self.db.delete(recipe)
        self.db.flush()

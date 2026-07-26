from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Favorite, Note, Rating


class FavoriteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: str, target_type: str, target_id: str) -> Favorite | None:
        stmt = select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.target_type == target_type,
            Favorite.target_id == target_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_for_user(self, user_id: str) -> list[Favorite]:
        stmt = (
            select(Favorite)
            .where(Favorite.user_id == user_id)
            .order_by(Favorite.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add(self, favorite: Favorite) -> Favorite:
        self.db.add(favorite)
        self.db.flush()
        return favorite

    def delete(self, favorite: Favorite) -> None:
        self.db.delete(favorite)
        self.db.flush()


class RatingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: str, recipe_id: str) -> Rating | None:
        stmt = select(Rating).where(
            Rating.user_id == user_id,
            Rating.recipe_id == recipe_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_for_recipe(self, recipe_id: str) -> list[Rating]:
        stmt = select(Rating).where(Rating.recipe_id == recipe_id)
        return list(self.db.execute(stmt).scalars().all())

    def add(self, rating: Rating) -> Rating:
        self.db.add(rating)
        self.db.flush()
        return rating


class NoteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, note_id: str) -> Note | None:
        return self.db.get(Note, note_id)

    def list_for_user(self, user_id: str, recipe_id: str | None = None) -> list[Note]:
        stmt = select(Note).where(Note.user_id == user_id)
        if recipe_id:
            stmt = stmt.where(Note.recipe_id == recipe_id)
        stmt = stmt.order_by(Note.updated_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def add(self, note: Note) -> Note:
        self.db.add(note)
        self.db.flush()
        return note

    def delete(self, note: Note) -> None:
        self.db.delete(note)
        self.db.flush()

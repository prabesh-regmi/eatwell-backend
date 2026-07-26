from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Favorite, Note, Rating, User
from app.repositories.content import SkillRepository, TipRepository
from app.repositories.engagement import FavoriteRepository, NoteRepository, RatingRepository
from app.repositories.recipes import RecipeRepository
from app.schemas.engagement import (
    FavoritePublic,
    FavoriteToggleResponse,
    NoteCreate,
    NotePublic,
    NoteUpdate,
    RatingPublic,
    RatingUpsertRequest,
)


class EngagementService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.favorites = FavoriteRepository(db)
        self.ratings = RatingRepository(db)
        self.notes = NoteRepository(db)
        self.recipes = RecipeRepository(db)
        self.skills = SkillRepository(db)
        self.tips = TipRepository(db)

    def _ensure_target(self, target_type: str, target_id: str) -> None:
        if target_type == "recipe":
            recipe = self.recipes.get_by_id(target_id)
            if not recipe or recipe.deleted_at is not None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        elif target_type == "skill":
            if not self.skills.get_by_id(target_id):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        elif target_type == "tip":
            if not self.tips.get_by_id(target_id):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid target_type")

    def list_favorites(self, user: User) -> list[FavoritePublic]:
        return [FavoritePublic.model_validate(f) for f in self.favorites.list_for_user(user.id)]

    def toggle_favorite(self, user: User, target_type: str, target_id: str) -> FavoriteToggleResponse:
        self._ensure_target(target_type, target_id)
        existing = self.favorites.get(user.id, target_type, target_id)
        if existing:
            self.favorites.delete(existing)
            if target_type == "recipe":
                recipe = self.recipes.get_by_id(target_id)
                if recipe and recipe.num_favorites > 0:
                    recipe.num_favorites -= 1
            self.db.commit()
            return FavoriteToggleResponse(favorited=False, favorite=None)

        favorite = Favorite(user_id=user.id, target_type=target_type, target_id=target_id)
        self.favorites.add(favorite)
        if target_type == "recipe":
            recipe = self.recipes.get_by_id(target_id)
            if recipe:
                recipe.num_favorites += 1
        self.db.commit()
        self.db.refresh(favorite)
        return FavoriteToggleResponse(
            favorited=True, favorite=FavoritePublic.model_validate(favorite)
        )

    def upsert_rating(self, user: User, body: RatingUpsertRequest) -> RatingPublic:
        # Half-star precision
        if abs(body.stars * 2 - round(body.stars * 2)) > 1e-9:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="stars must be in 0.5 increments"
            )
        recipe = self.recipes.get_by_id(body.recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")

        existing = self.ratings.get(user.id, body.recipe_id)
        if existing:
            existing.stars = body.stars
            self.db.flush()
        else:
            existing = Rating(user_id=user.id, recipe_id=body.recipe_id, stars=body.stars)
            self.ratings.add(existing)

        all_ratings = self.ratings.list_for_recipe(body.recipe_id)
        recipe.num_ratings = len(all_ratings)
        recipe.avg_rating = (
            sum(r.stars for r in all_ratings) / len(all_ratings) if all_ratings else 0.0
        )
        self.db.commit()
        self.db.refresh(existing)
        return RatingPublic.model_validate(existing)

    def list_notes(self, user: User, recipe_id: str | None = None) -> list[NotePublic]:
        return [
            NotePublic.model_validate(n)
            for n in self.notes.list_for_user(user.id, recipe_id=recipe_id)
        ]

    def create_note(self, user: User, body: NoteCreate) -> NotePublic:
        recipe = self.recipes.get_by_id(body.recipe_id)
        if not recipe or recipe.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
        note = Note(user_id=user.id, recipe_id=body.recipe_id, body=body.body)
        self.notes.add(note)
        self.db.commit()
        self.db.refresh(note)
        return NotePublic.model_validate(note)

    def update_note(self, user: User, note_id: str, body: NoteUpdate) -> NotePublic:
        note = self.notes.get_by_id(note_id)
        if not note or note.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
        note.body = body.body
        self.db.commit()
        self.db.refresh(note)
        return NotePublic.model_validate(note)

    def delete_note(self, user: User, note_id: str) -> None:
        note = self.notes.get_by_id(note_id)
        if not note or note.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
        self.notes.delete(note)
        self.db.commit()

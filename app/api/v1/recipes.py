from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import CurrentUser, require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.recipes import RecipeAssetInput, RecipeAssetReplace, RecipeCreate, RecipePublic, RecipeUpdate
from app.services.recipes import RecipeService

router = APIRouter(prefix="/recipes", tags=["recipes"])


@router.get("", response_model=list[RecipePublic])
def list_recipes(
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    scope: Annotated[str | None, Query()] = "mine",
) -> list[RecipePublic]:
    return RecipeService(db).list_for_user(user, scope=scope)


@router.get("/visible", response_model=list[RecipePublic])
def list_visible_recipes(
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> list[RecipePublic]:
    return RecipeService(db).list_for_user(user, scope="visible")


@router.post("", response_model=RecipePublic)
def create_recipe(
    body: RecipeCreate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_RECIPES_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).create(body, actor)


@router.get("/{recipe_id}", response_model=RecipePublic)
def get_recipe(
    recipe_id: str,
    _user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).get(recipe_id)


@router.patch("/{recipe_id}", response_model=RecipePublic)
def update_recipe(
    recipe_id: str,
    body: RecipeUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_RECIPES_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).update(recipe_id, body, actor)


@router.post("/{recipe_id}/assets", response_model=RecipePublic)
def add_recipe_asset(
    recipe_id: str,
    body: RecipeAssetInput,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_RECIPES_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).add_asset(recipe_id, body, actor)


@router.put("/{recipe_id}/assets/{asset_id}", response_model=RecipePublic)
def replace_recipe_asset(
    recipe_id: str,
    asset_id: str,
    body: RecipeAssetReplace,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_RECIPES_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).replace_asset(recipe_id, asset_id, body, actor)


@router.delete("/{recipe_id}/assets/{asset_id}", response_model=RecipePublic)
def delete_recipe_asset(
    recipe_id: str,
    asset_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_RECIPES_WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).delete_asset(recipe_id, asset_id, actor)


@router.delete("/{recipe_id}", response_model=RecipePublic)
def soft_delete_recipe(
    recipe_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).soft_delete(recipe_id, actor)


@router.post("/{recipe_id}/restore", response_model=RecipePublic)
def restore_recipe(
    recipe_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> RecipePublic:
    return RecipeService(db).restore(recipe_id, actor)


@router.delete("/{recipe_id}/hard", response_model=MessageResponse)
def hard_delete_recipe(
    recipe_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_TRASH))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    RecipeService(db).hard_delete(recipe_id, actor)
    return MessageResponse(message="Recipe permanently deleted")

from fastapi import APIRouter

from app.api.v1 import (
    admin_users,
    auth,
    favorites,
    files,
    invitations,
    notes,
    programs,
    ratings,
    recipes,
    skills,
    tips,
    trash,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(invitations.router)
api_router.include_router(files.router)
api_router.include_router(programs.router)
api_router.include_router(recipes.router)
api_router.include_router(skills.router)
api_router.include_router(tips.router)
api_router.include_router(favorites.router)
api_router.include_router(ratings.router)
api_router.include_router(notes.router)
api_router.include_router(trash.router)
api_router.include_router(admin_users.router)


@api_router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

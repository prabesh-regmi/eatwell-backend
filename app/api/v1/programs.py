from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import Permission
from app.dependencies.auth import require_permissions
from app.models import User
from app.schemas.auth import MessageResponse
from app.schemas.programs import (
    ProgramClientAssign,
    ProgramClientPublic,
    ProgramCreate,
    ProgramDetail,
    ProgramPublic,
    ProgramRecipeAssign,
    ProgramRecipePublic,
    ProgramRecipeWeekUpdate,
    ProgramUpdate,
)
from app.services.programs import ProgramService

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=list[ProgramPublic])
def list_programs(
    _actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> list[ProgramPublic]:
    return ProgramService(db).list_programs()


@router.post("", response_model=ProgramPublic)
def create_program(
    body: ProgramCreate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> ProgramPublic:
    return ProgramService(db).create(body, actor)


@router.get("/{program_id}", response_model=ProgramDetail)
def get_program(
    program_id: str,
    _actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> ProgramDetail:
    return ProgramService(db).get_program(program_id)


@router.patch("/{program_id}", response_model=ProgramPublic)
def update_program(
    program_id: str,
    body: ProgramUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> ProgramPublic:
    return ProgramService(db).update(program_id, body, actor)


@router.delete("/{program_id}", response_model=MessageResponse)
def delete_program(
    program_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    ProgramService(db).delete(program_id, actor)
    return MessageResponse(message="Program deleted")


@router.post("/{program_id}/recipes", response_model=list[ProgramRecipePublic])
def assign_program_recipe(
    program_id: str,
    body: ProgramRecipeAssign,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> list[ProgramRecipePublic]:
    return ProgramService(db).assign_recipe(
        program_id,
        actor,
        recipe_id=body.recipe_id,
        recipe_ids=body.recipe_ids,
        week=body.week,
    )


@router.patch(
    "/{program_id}/recipes/assignments/{assignment_id}",
    response_model=ProgramRecipePublic,
)
def update_program_recipe_week(
    program_id: str,
    assignment_id: str,
    body: ProgramRecipeWeekUpdate,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> ProgramRecipePublic:
    return ProgramService(db).update_recipe_week(program_id, assignment_id, body.week, actor)


@router.delete(
    "/{program_id}/recipes/assignments/{assignment_id}",
    response_model=MessageResponse,
)
def unassign_program_recipe_assignment(
    program_id: str,
    assignment_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    ProgramService(db).unassign_recipe_assignment(program_id, assignment_id, actor)
    return MessageResponse(message="Recipe unassigned")


@router.delete("/{program_id}/recipes/{recipe_id}", response_model=MessageResponse)
def unassign_program_recipe(
    program_id: str,
    recipe_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    ProgramService(db).unassign_recipe(program_id, recipe_id, actor)
    return MessageResponse(message="Recipe unassigned")


@router.post("/{program_id}/clients", response_model=ProgramClientPublic)
def assign_program_client(
    program_id: str,
    body: ProgramClientAssign,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> ProgramClientPublic:
    return ProgramService(db).assign_client(program_id, body.client_user_id, actor)


@router.delete("/{program_id}/clients/{client_user_id}", response_model=MessageResponse)
def unassign_program_client(
    program_id: str,
    client_user_id: str,
    actor: Annotated[User, Depends(require_permissions(Permission.ADMIN_PROGRAMS_MANAGE))],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    ProgramService(db).unassign_client(program_id, client_user_id, actor)
    return MessageResponse(message="Client unassigned")

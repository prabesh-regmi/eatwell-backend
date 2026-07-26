from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.models import Program, ProgramClient, ProgramRecipe, User
from app.repositories.programs import ProgramRepository
from app.repositories.recipes import RecipeRepository
from app.repositories.users import UserRepository
from app.schemas.programs import (
    ProgramClientPublic,
    ProgramCreate,
    ProgramDetail,
    ProgramPublic,
    ProgramRecipePublic,
    ProgramUpdate,
)
from app.services.activity import log_activity, resolve_actor_names, stamp_create, stamp_update


class ProgramService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.programs = ProgramRepository(db)
        self.recipes = RecipeRepository(db)
        self.users = UserRepository(db)

    def _to_public(self, program: Program) -> ProgramPublic:
        # Prefer already-loaded collections; avoid accidental lazy loads on create.
        recipes = program.__dict__.get("recipes")
        clients = program.__dict__.get("clients")
        created_by_name, updated_by_name = resolve_actor_names(
            self.db, program.created_by_user_id, program.updated_by_user_id
        )
        return ProgramPublic(
            id=program.id,
            name=program.name,
            number_of_weeks=program.number_of_weeks,
            start_at=program.start_at,
            end_at=program.end_at,
            created_at=program.created_at,
            updated_at=getattr(program, "updated_at", None),
            created_by_user_id=program.created_by_user_id,
            updated_by_user_id=program.updated_by_user_id,
            created_by_name=created_by_name,
            updated_by_name=updated_by_name,
            recipe_count=len(recipes) if recipes is not None else 0,
            client_count=len(clients) if clients is not None else 0,
        )

    def list_programs(self) -> list[ProgramPublic]:
        return [self._to_public(p) for p in self.programs.list_all()]

    def get_program(self, program_id: str) -> ProgramDetail:
        program = self.programs.get_detail(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        recipes = sorted(
            program.recipes,
            key=lambda r: (r.week if r.week != 0 else 999, r.recipe_id),
        )
        base = self._to_public(program)
        return ProgramDetail(
            **base.model_dump(),
            recipes=[ProgramRecipePublic.model_validate(r) for r in recipes],
            clients=[ProgramClientPublic.model_validate(c) for c in program.clients],
        )

    def create(self, body: ProgramCreate, actor: User) -> ProgramPublic:
        program = Program(
            name=body.name.strip(),
            number_of_weeks=body.number_of_weeks,
            start_at=body.start_at,
            end_at=body.end_at,
        )
        stamp_create(program, actor)
        self.programs.add(program)
        log_activity(
            self.db,
            actor=actor,
            action="create",
            entity_type="program",
            entity_id=program.id,
            summary=f"Created program “{program.name}”",
        )
        self.db.commit()
        self.db.refresh(program)
        return self._to_public(program)

    def update(self, program_id: str, body: ProgramUpdate, actor: User) -> ProgramPublic:
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        data = body.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            data["name"] = data["name"].strip()
        for key, value in data.items():
            setattr(program, key, value)
        stamp_update(program, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update",
            entity_type="program",
            entity_id=program.id,
            summary=f"Updated program “{program.name}”",
            meta={"fields": list(data.keys())},
        )
        self.db.commit()
        self.db.refresh(program)
        detail = self.programs.get_detail(program_id)
        return self._to_public(detail or program)

    def delete(self, program_id: str, actor: User) -> None:
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        name = program.name
        eid = program.id
        log_activity(
            self.db,
            actor=actor,
            action="delete",
            entity_type="program",
            entity_id=eid,
            summary=f"Deleted program “{name}”",
        )
        self.programs.delete(program)
        self.db.commit()

    def assign_recipe(
        self,
        program_id: str,
        actor: User,
        *,
        recipe_id: str | None = None,
        recipe_ids: list[str] | None = None,
        week: int = 0,
    ) -> list[ProgramRecipePublic]:
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        ids = list(recipe_ids or [])
        if recipe_id:
            ids.append(recipe_id)
        seen: set[str] = set()
        ordered: list[str] = []
        for rid in ids:
            if not rid or rid in seen:
                continue
            seen.add(rid)
            ordered.append(rid)
        if not ordered:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="recipe_id or recipe_ids is required",
            )
        if week > program.number_of_weeks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="week exceeds program number_of_weeks",
            )
        created: list[ProgramRecipe] = []
        for rid in ordered:
            recipe = self.recipes.get_by_id(rid)
            if not recipe or recipe.deleted_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Recipe not found: {rid}",
                )
            row = ProgramRecipe(program_id=program_id, recipe_id=rid, week=week)
            self.programs.add_program_recipe(row)
            created.append(row)
        stamp_update(program, actor)
        log_activity(
            self.db,
            actor=actor,
            action="assign_recipes",
            entity_type="program",
            entity_id=program.id,
            summary=f"Assigned {len(created)} recipe(s) to “{program.name}”",
            meta={"recipe_ids": ordered, "week": week},
        )
        self.db.commit()
        for row in created:
            self.db.refresh(row)
        return [ProgramRecipePublic.model_validate(r) for r in created]

    def update_recipe_week(
        self, program_id: str, assignment_id: str, week: int, actor: User
    ) -> ProgramRecipePublic:
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        if week > program.number_of_weeks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="week exceeds program number_of_weeks",
            )
        row = self.programs.get_program_recipe_by_id(assignment_id)
        if not row or row.program_id != program_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Program recipe not found"
            )
        row.week = week
        stamp_update(program, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update_recipe_week",
            entity_type="program",
            entity_id=program.id,
            summary=f"Set recipe week to {week} on “{program.name}”",
            meta={"assignment_id": assignment_id, "week": week},
        )
        self.db.commit()
        self.db.refresh(row)
        return ProgramRecipePublic.model_validate(row)

    def unassign_recipe_assignment(self, program_id: str, assignment_id: str, actor: User) -> None:
        program = self.programs.get_by_id(program_id)
        row = self.programs.get_program_recipe_by_id(assignment_id)
        if not row or row.program_id != program_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Program recipe not found"
            )
        self.programs.delete_program_recipe(row)
        if program:
            stamp_update(program, actor)
            log_activity(
                self.db,
                actor=actor,
                action="unassign_recipe",
                entity_type="program",
                entity_id=program.id,
                summary=f"Removed recipe assignment from “{program.name}”",
                meta={"assignment_id": assignment_id},
            )
        self.db.commit()

    def unassign_recipe(self, program_id: str, recipe_id: str, actor: User) -> None:
        """Legacy: removes the first matching assignment for recipe_id."""
        program = self.programs.get_by_id(program_id)
        row = self.programs.get_program_recipe(program_id, recipe_id)
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Program recipe not found"
            )
        self.programs.delete_program_recipe(row)
        if program:
            stamp_update(program, actor)
            log_activity(
                self.db,
                actor=actor,
                action="unassign_recipe",
                entity_type="program",
                entity_id=program.id,
                summary=f"Removed recipe from “{program.name}”",
                meta={"recipe_id": recipe_id},
            )
        self.db.commit()

    def assign_client(self, program_id: str, client_user_id: str, actor: User) -> ProgramClientPublic:
        program = self.programs.get_by_id(program_id)
        if not program:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Program not found")
        client = self.users.get_by_id(client_user_id)
        if not client:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client user not found")
        if client.role != Role.CLIENT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="client_user_id must be a CLIENT"
            )
        existing = self.programs.get_program_client(program_id, client_user_id)
        if existing:
            return ProgramClientPublic.model_validate(existing)
        row = ProgramClient(program_id=program_id, client_user_id=client_user_id)
        self.programs.add_program_client(row)
        stamp_update(program, actor)
        log_activity(
            self.db,
            actor=actor,
            action="assign_client",
            entity_type="program",
            entity_id=program.id,
            summary=f"Assigned client to “{program.name}”",
            meta={"client_user_id": client_user_id},
        )
        self.db.commit()
        self.db.refresh(row)
        return ProgramClientPublic.model_validate(row)

    def unassign_client(self, program_id: str, client_user_id: str, actor: User) -> None:
        program = self.programs.get_by_id(program_id)
        row = self.programs.get_program_client(program_id, client_user_id)
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Program client not found"
            )
        self.programs.delete_program_client(row)
        if program:
            stamp_update(program, actor)
            log_activity(
                self.db,
                actor=actor,
                action="unassign_client",
                entity_type="program",
                entity_id=program.id,
                summary=f"Removed client from “{program.name}”",
                meta={"client_user_id": client_user_id},
            )
        self.db.commit()

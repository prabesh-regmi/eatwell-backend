from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models import Enrollment, Program, ProgramClient, ProgramRecipe


class ProgramRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, program_id: str) -> Program | None:
        return self.db.get(Program, program_id)

    def get_detail(self, program_id: str) -> Program | None:
        stmt = (
            select(Program)
            .where(Program.id == program_id)
            .options(
                selectinload(Program.recipes),
                selectinload(Program.clients),
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_all(self) -> list[Program]:
        stmt = (
            select(Program)
            .options(
                selectinload(Program.recipes),
                selectinload(Program.clients),
            )
            .order_by(Program.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add(self, program: Program) -> Program:
        self.db.add(program)
        self.db.flush()
        return program

    def delete(self, program: Program) -> None:
        self.db.delete(program)
        self.db.flush()

    def get_program_recipe(self, program_id: str, recipe_id: str) -> ProgramRecipe | None:
        stmt = select(ProgramRecipe).where(
            ProgramRecipe.program_id == program_id,
            ProgramRecipe.recipe_id == recipe_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_program_recipe_by_id(self, assignment_id: str) -> ProgramRecipe | None:
        return self.db.get(ProgramRecipe, assignment_id)

    def list_program_recipes(self, program_id: str) -> list[ProgramRecipe]:
        stmt = (
            select(ProgramRecipe)
            .where(ProgramRecipe.program_id == program_id)
            .order_by(ProgramRecipe.week.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add_program_recipe(self, row: ProgramRecipe) -> ProgramRecipe:
        self.db.add(row)
        self.db.flush()
        return row

    def delete_program_recipe(self, row: ProgramRecipe) -> None:
        self.db.delete(row)
        self.db.flush()

    def get_program_client(self, program_id: str, client_user_id: str) -> ProgramClient | None:
        stmt = select(ProgramClient).where(
            ProgramClient.program_id == program_id,
            ProgramClient.client_user_id == client_user_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_programs_for_client(self, client_user_id: str) -> list[Program]:
        stmt = (
            select(Program)
            .join(ProgramClient, ProgramClient.program_id == Program.id)
            .where(ProgramClient.client_user_id == client_user_id)
            .order_by(Program.name.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add_program_client(self, row: ProgramClient) -> ProgramClient:
        self.db.add(row)
        self.db.flush()
        return row

    def delete_program_client(self, row: ProgramClient) -> None:
        self.db.delete(row)
        self.db.flush()

    def list_enrollments(self, program_id: str) -> list[Enrollment]:
        stmt: Select[tuple[Enrollment]] = select(Enrollment).where(
            Enrollment.program_id == program_id
        )
        return list(self.db.execute(stmt).scalars().all())

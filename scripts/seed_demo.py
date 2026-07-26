"""Seed demo admin/client/user + a 4-week program with sample content."""

from app.core.database import Base, engine
import app.models  # noqa: F401


def seed_demo() -> None:
    from sqlalchemy.orm import Session

    from app.core.permissions import Role
    from app.core.security import hash_password
    from app.models import (
        Enrollment,
        EnrollmentStatus,
        Program,
        ProgramClient,
        ProgramRecipe,
        Recipe,
        Skill,
        Tip,
        User,
    )
    from app.repositories.users import UserRepository

    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        users = UserRepository(db)

        admin = users.get_by_email("admin@example.com")
        if not admin:
            admin = User(
                id="5985bf68-9fa6-40c0-9f23-a40d1ca2c062",
                email="admin@example.com",
                hashed_password=hash_password("ChangeMe123!"),
                role=Role.ADMIN,
                first_name="EatWell",
                last_name="Admin",
                profile_completed=True,
                times_visited=0,
                provider="password",
                creation_source="ADMIN",
            )
            users.add(admin)
            print("Created admin@example.com / ChangeMe123!")
        else:
            print("Admin already exists")

        client = users.get_by_email("client@example.com")
        if not client:
            client = User(
                email="client@example.com",
                hashed_password=hash_password("ChangeMe123!"),
                role=Role.CLIENT,
                first_name="Org",
                last_name="Client",
                profile_completed=True,
                times_visited=0,
                provider="password",
                creation_source="ADMIN",
            )
            users.add(client)
            print("Created client@example.com / ChangeMe123!")
        else:
            print("Client already exists")

        # Use .first() for existence checks so partial/duplicate seed runs don't raise
        # MultipleResultsFound (ProgramRecipe intentionally allows same recipe across weeks).
        program = db.query(Program).filter_by(name="Demo 4-Week Program").first()
        if not program:
            program = Program(name="Demo 4-Week Program", number_of_weeks=4)
            db.add(program)
            db.flush()
            print("Created demo program")
        else:
            print("Demo program already exists")

        if not db.query(ProgramClient).filter_by(
            program_id=program.id, client_user_id=client.id
        ).first():
            db.add(ProgramClient(program_id=program.id, client_user_id=client.id))

        skill = db.query(Skill).filter_by(name="Knife Skills Basics").first()
        if not skill:
            skill = Skill(
                name="Knife Skills Basics",
                description="Safe cutting techniques for everyday cooking.",
                vimeo_id="000000001",
            )
            db.add(skill)
            db.flush()
            print("Created skill")

        tip = db.query(Tip).filter_by(name="Meal Prep Sunday").first()
        if not tip:
            tip = Tip(
                name="Meal Prep Sunday",
                description="Batch cook grains and chop produce once a week.",
                vimeo_id="000000002",
            )
            db.add(tip)
            db.flush()
            print("Created tip")

        recipe_specs = [
            ("Week 1: Veggie Stir Fry", 1),
            ("Week 2: Sheet Pan Salmon", 2),
            ("Week 3: Black Bean Tacos", 3),
        ]
        for name, week in recipe_specs:
            recipe = db.query(Recipe).filter_by(name=name).first()
            if not recipe:
                recipe = Recipe(
                    name=name,
                    description=f"Demo recipe for week {week}.",
                    ingredients="See booklet",
                    skill_id=skill.id,
                    tip_id=tip.id,
                )
                db.add(recipe)
                db.flush()
            if not db.query(ProgramRecipe).filter_by(
                program_id=program.id, recipe_id=recipe.id, week=week
            ).first():
                db.add(ProgramRecipe(program_id=program.id, recipe_id=recipe.id, week=week))

        user = users.get_by_email("user@example.com")
        if not user:
            user = User(
                email="user@example.com",
                hashed_password=hash_password("ChangeMe123!"),
                role=Role.USER,
                first_name="Demo",
                last_name="Participant",
                profile_completed=True,
                sponsor_client_id=client.id,
                times_visited=0,
                provider="password",
                creation_source="ADMIN",
            )
            users.add(user)
            print("Created user@example.com / ChangeMe123!")
        else:
            print("User already exists")

        active = (
            db.query(Enrollment)
            .filter_by(user_id=user.id, status=EnrollmentStatus.ACTIVE)
            .first()
        )
        if not active:
            db.add(
                Enrollment(
                    user_id=user.id,
                    program_id=program.id,
                    status=EnrollmentStatus.ACTIVE,
                )
            )
            print("Enrolled user in demo program")

        db.commit()
        print("Demo seed complete.")


if __name__ == "__main__":
    seed_demo()

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Skill, Tip


class SkillRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, skill_id: str) -> Skill | None:
        return self.db.get(Skill, skill_id)

    def list_all(self) -> list[Skill]:
        stmt = (
            select(Skill)
            .where(Skill.deleted_at.is_(None))
            .order_by(Skill.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_deleted(self) -> list[Skill]:
        stmt = (
            select(Skill)
            .where(Skill.deleted_at.is_not(None))
            .order_by(Skill.deleted_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add(self, skill: Skill) -> Skill:
        self.db.add(skill)
        self.db.flush()
        return skill

    def delete(self, skill: Skill) -> None:
        self.db.delete(skill)
        self.db.flush()


class TipRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, tip_id: str) -> Tip | None:
        return self.db.get(Tip, tip_id)

    def list_all(self) -> list[Tip]:
        stmt = (
            select(Tip)
            .where(Tip.deleted_at.is_(None))
            .order_by(Tip.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_deleted(self) -> list[Tip]:
        stmt = (
            select(Tip)
            .where(Tip.deleted_at.is_not(None))
            .order_by(Tip.deleted_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def add(self, tip: Tip) -> Tip:
        self.db.add(tip)
        self.db.flush()
        return tip

    def delete(self, tip: Tip) -> None:
        self.db.delete(tip)
        self.db.flush()

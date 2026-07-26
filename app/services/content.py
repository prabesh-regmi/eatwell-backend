from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Skill, Tip, User
from app.repositories.content import SkillRepository, TipRepository
from app.schemas.content import (
    SkillCreate,
    SkillPublic,
    SkillUpdate,
    TipCreate,
    TipPublic,
    TipUpdate,
)
from app.services.activity import log_activity, resolve_actor_names, stamp_create, stamp_update


class SkillService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.skills = SkillRepository(db)

    def _resolve_deleted_by_name(self, deleted_by_user_id: str | None) -> str | None:
        if not deleted_by_user_id:
            return None
        user = self.db.get(User, deleted_by_user_id)
        if not user:
            return None
        from app.services.activity import user_display_name
        return user_display_name(user)

    def _to_public(self, skill: Skill) -> SkillPublic:
        created_by_name, updated_by_name = resolve_actor_names(
            self.db, skill.created_by_user_id, skill.updated_by_user_id
        )
        data = SkillPublic.model_validate(skill)
        return data.model_copy(
            update={
                "created_by_name": created_by_name,
                "updated_by_name": updated_by_name,
                "deleted_by_name": self._resolve_deleted_by_name(skill.deleted_by_user_id),
            }
        )

    def list_all(self) -> list[SkillPublic]:
        return [self._to_public(s) for s in self.skills.list_all()]

    def get(self, skill_id: str) -> SkillPublic:
        skill = self.skills.get_by_id(skill_id)
        if not skill or skill.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        return self._to_public(skill)

    def create(self, body: SkillCreate, actor: User) -> SkillPublic:
        skill = Skill(
            name=body.name.strip(),
            vimeo_id=body.vimeo_id,
            description=body.description,
            image_key=body.image_key,
        )
        stamp_create(skill, actor)
        self.skills.add(skill)
        log_activity(
            self.db,
            actor=actor,
            action="create",
            entity_type="skill",
            entity_id=skill.id,
            summary=f"Created skill \u201c{skill.name}\u201d",
        )
        self.db.commit()
        self.db.refresh(skill)
        return self._to_public(skill)

    def update(self, skill_id: str, body: SkillUpdate, actor: User) -> SkillPublic:
        skill = self.skills.get_by_id(skill_id)
        if not skill or skill.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        data = body.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            data["name"] = data["name"].strip()
        for key, value in data.items():
            setattr(skill, key, value)
        stamp_update(skill, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update",
            entity_type="skill",
            entity_id=skill.id,
            summary=f"Updated skill \u201c{skill.name}\u201d",
            meta={"fields": list(data.keys())},
        )
        self.db.commit()
        self.db.refresh(skill)
        return self._to_public(skill)

    def delete(self, skill_id: str, actor: User) -> SkillPublic:
        skill = self.skills.get_by_id(skill_id)
        if not skill:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        if skill.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill already deleted")
        skill.deleted_at = datetime.now(UTC)
        skill.deleted_by_user_id = actor.id
        stamp_update(skill, actor)
        log_activity(
            self.db,
            actor=actor,
            action="soft_delete",
            entity_type="skill",
            entity_id=skill.id,
            summary=f"Moved skill \u201c{skill.name}\u201d to trash",
        )
        self.db.commit()
        self.db.refresh(skill)
        return self._to_public(skill)

    def restore(self, skill_id: str, actor: User) -> SkillPublic:
        skill = self.skills.get_by_id(skill_id)
        if not skill:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        if skill.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill is not deleted")
        skill.deleted_at = None
        skill.deleted_by_user_id = None
        stamp_update(skill, actor)
        log_activity(
            self.db,
            actor=actor,
            action="restore",
            entity_type="skill",
            entity_id=skill.id,
            summary=f"Restored skill \u201c{skill.name}\u201d from trash",
        )
        self.db.commit()
        self.db.refresh(skill)
        return self._to_public(skill)

    def hard_delete(self, skill_id: str, actor: User) -> None:
        skill = self.skills.get_by_id(skill_id)
        if not skill:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
        name = skill.name
        eid = skill.id
        log_activity(
            self.db,
            actor=actor,
            action="hard_delete",
            entity_type="skill",
            entity_id=eid,
            summary=f"Permanently deleted skill \u201c{name}\u201d",
        )
        self.skills.delete(skill)
        self.db.commit()


class TipService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tips = TipRepository(db)

    def _resolve_deleted_by_name(self, deleted_by_user_id: str | None) -> str | None:
        if not deleted_by_user_id:
            return None
        user = self.db.get(User, deleted_by_user_id)
        if not user:
            return None
        from app.services.activity import user_display_name
        return user_display_name(user)

    def _to_public(self, tip: Tip) -> TipPublic:
        created_by_name, updated_by_name = resolve_actor_names(
            self.db, tip.created_by_user_id, tip.updated_by_user_id
        )
        data = TipPublic.model_validate(tip)
        return data.model_copy(
            update={
                "created_by_name": created_by_name,
                "updated_by_name": updated_by_name,
                "deleted_by_name": self._resolve_deleted_by_name(tip.deleted_by_user_id),
            }
        )

    def list_all(self) -> list[TipPublic]:
        return [self._to_public(t) for t in self.tips.list_all()]

    def get(self, tip_id: str) -> TipPublic:
        tip = self.tips.get_by_id(tip_id)
        if not tip or tip.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        return self._to_public(tip)

    def create(self, body: TipCreate, actor: User) -> TipPublic:
        tip = Tip(
            name=body.name.strip(),
            vimeo_id=body.vimeo_id,
            description=body.description,
            image_key=body.image_key,
        )
        stamp_create(tip, actor)
        self.tips.add(tip)
        log_activity(
            self.db,
            actor=actor,
            action="create",
            entity_type="tip",
            entity_id=tip.id,
            summary=f"Created tip \u201c{tip.name}\u201d",
        )
        self.db.commit()
        self.db.refresh(tip)
        return self._to_public(tip)

    def update(self, tip_id: str, body: TipUpdate, actor: User) -> TipPublic:
        tip = self.tips.get_by_id(tip_id)
        if not tip or tip.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        data = body.model_dump(exclude_unset=True)
        if "name" in data and data["name"] is not None:
            data["name"] = data["name"].strip()
        for key, value in data.items():
            setattr(tip, key, value)
        stamp_update(tip, actor)
        log_activity(
            self.db,
            actor=actor,
            action="update",
            entity_type="tip",
            entity_id=tip.id,
            summary=f"Updated tip \u201c{tip.name}\u201d",
            meta={"fields": list(data.keys())},
        )
        self.db.commit()
        self.db.refresh(tip)
        return self._to_public(tip)

    def delete(self, tip_id: str, actor: User) -> TipPublic:
        tip = self.tips.get_by_id(tip_id)
        if not tip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        if tip.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tip already deleted")
        tip.deleted_at = datetime.now(UTC)
        tip.deleted_by_user_id = actor.id
        stamp_update(tip, actor)
        log_activity(
            self.db,
            actor=actor,
            action="soft_delete",
            entity_type="tip",
            entity_id=tip.id,
            summary=f"Moved tip \u201c{tip.name}\u201d to trash",
        )
        self.db.commit()
        self.db.refresh(tip)
        return self._to_public(tip)

    def restore(self, tip_id: str, actor: User) -> TipPublic:
        tip = self.tips.get_by_id(tip_id)
        if not tip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        if tip.deleted_at is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tip is not deleted")
        tip.deleted_at = None
        tip.deleted_by_user_id = None
        stamp_update(tip, actor)
        log_activity(
            self.db,
            actor=actor,
            action="restore",
            entity_type="tip",
            entity_id=tip.id,
            summary=f"Restored tip \u201c{tip.name}\u201d from trash",
        )
        self.db.commit()
        self.db.refresh(tip)
        return self._to_public(tip)

    def hard_delete(self, tip_id: str, actor: User) -> None:
        tip = self.tips.get_by_id(tip_id)
        if not tip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tip not found")
        name = tip.name
        eid = tip.id
        log_activity(
            self.db,
            actor=actor,
            action="hard_delete",
            entity_type="tip",
            entity_id=eid,
            summary=f"Permanently deleted tip \u201c{name}\u201d",
        )
        self.tips.delete(tip)
        self.db.commit()

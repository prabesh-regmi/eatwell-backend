from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Enrollment, EnrollmentStatus, Program, ProgramClient, ProgramRecipe, User
from scripts.migrate_firestore.common import admin_id, firestore_ts_to_dt, ms_to_dt
from scripts.migrate_firestore.id_map import IdMap

logger = logging.getLogger(__name__)


def _normalize_program_recipes(raw: object) -> list[tuple[str, int]]:
    """Accept dict {recipeId: week} or list [{recipeId, week|date}]."""
    out: list[tuple[str, int]] = []
    if isinstance(raw, dict):
        for recipe_id, week in raw.items():
            if not recipe_id:
                continue
            try:
                w = int(week)
            except (TypeError, ValueError):
                w = 0
            out.append((str(recipe_id), w))
        return out
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            rid = item.get("recipeId")
            if not rid:
                continue
            week_val = item.get("week", item.get("date", 0))
            try:
                w = int(week_val)
            except (TypeError, ValueError):
                w = 0
            out.append((str(rid), w))
    return out


def seed_programs(db: Session, rows: list[dict], ids: IdMap) -> int:
    created = 0
    for row in rows:
        old_id = row.get("id")
        if not old_id:
            continue
        new_id = ids.ensure("program", old_id)
        if db.get(Program, new_id):
            continue

        program = Program(
            id=new_id,
            name=(row.get("programName") or "Untitled program").strip(),
            number_of_weeks=int(row.get("numberOfWeeks") or 8),
            start_at=ms_to_dt(row.get("programStartDate")),
            end_at=ms_to_dt(row.get("programEndDate")),
            created_by_user_id=admin_id(),
            updated_by_user_id=admin_id(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(program)
        db.flush()

        for old_client in row.get("programClients") or []:
            client_new = ids.get("user", old_client)
            if not client_new or not db.get(User, client_new):
                logger.warning(
                    "Skip program client %s (user missing) on %s",
                    old_client,
                    old_id,
                )
                continue
            exists = (
                db.query(ProgramClient)
                .filter_by(program_id=new_id, client_user_id=client_new)
                .first()
            )
            if not exists:
                db.add(ProgramClient(program_id=new_id, client_user_id=client_new))

        for old_recipe, week in _normalize_program_recipes(row.get("programRecipes")):
            recipe_new = ids.get("recipe", old_recipe)
            if not recipe_new:
                logger.warning("Skip unknown recipe %s on program %s", old_recipe, old_id)
                continue
            db.add(
                ProgramRecipe(program_id=new_id, recipe_id=recipe_new, week=week)
            )

        created += 1
    db.flush()
    logger.info("Programs created: %s", created)
    return created


def seed_program_clients_again(db: Session, rows: list[dict], ids: IdMap) -> int:
    """Second pass after users exist — attach any clients that were skipped earlier."""
    linked = 0
    for row in rows:
        old_id = row.get("id")
        if not old_id:
            continue
        new_id = ids.get("program", old_id)
        if not new_id or not db.get(Program, new_id):
            continue
        for old_client in row.get("programClients") or []:
            client_new = ids.get("user", old_client)
            if not client_new or not db.get(User, client_new):
                continue
            exists = (
                db.query(ProgramClient)
                .filter_by(program_id=new_id, client_user_id=client_new)
                .first()
            )
            if not exists:
                db.add(ProgramClient(program_id=new_id, client_user_id=client_new))
                linked += 1
    db.flush()
    return linked


def seed_enrollments(db: Session, rows: list[dict], ids: IdMap) -> int:
    created = 0
    for row in rows:
        old_program = row.get("id")
        if not old_program:
            continue
        program_new = ids.get("program", old_program)
        if not program_new:
            continue
        users = row.get("programUsers") or {}
        if not isinstance(users, dict):
            continue
        for old_user, meta in users.items():
            user_new = ids.get("user", old_user)
            if not user_new:
                logger.warning(
                    "Skip enrollment for missing user %s on program %s",
                    old_user,
                    old_program,
                )
                continue
            exists = (
                db.query(Enrollment)
                .filter_by(user_id=user_new, program_id=program_new)
                .first()
            )
            if exists:
                continue
            joined = None
            if isinstance(meta, dict):
                joined = firestore_ts_to_dt(meta.get("joinedAt"))
            db.add(
                Enrollment(
                    user_id=user_new,
                    program_id=program_new,
                    joined_at=joined or datetime.now(UTC),
                    status=EnrollmentStatus.ACTIVE,
                )
            )
            created += 1
    db.flush()
    logger.info("Enrollments created: %s", created)
    return created

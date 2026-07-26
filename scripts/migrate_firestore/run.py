"""CLI entry: migrate Firestore JSON exports into the EatWell database."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.database import Base, engine
from app.core.permissions import Role
from app.core.security import hash_password
from app.models import User  # noqa: F401 — register models
import app.models  # noqa: F401
from app.core.config import get_settings
from scripts.migrate_firestore.assets import AssetStore
from scripts.migrate_firestore.common import (
    ADMIN_EMAIL,
    ADMIN_ID,
    ADMIN_PASSWORD,
    set_admin_id,
)
from scripts.migrate_firestore.id_map import IdMap
from scripts.migrate_firestore.mappers.engagement import seed_engagement
from scripts.migrate_firestore.mappers.programs import (
    seed_enrollments,
    seed_program_clients_again,
    seed_programs,
)
from scripts.migrate_firestore.mappers.recipes import seed_recipes
from scripts.migrate_firestore.mappers.skills import seed_skills
from scripts.migrate_firestore.mappers.tips import seed_tips
from scripts.migrate_firestore.mappers.users import seed_users

logger = logging.getLogger("migrate_firestore")


def _repo_exports_default() -> Path:
    # eatwell-backend/scripts/migrate_firestore/run.py → repo root exports/
    return Path(__file__).resolve().parents[3] / "exports"


def _load_json(path: Path) -> list[dict]:
    if not path.exists():
        logger.warning("Missing export file: %s", path)
        return []
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise SystemExit(f"Expected list in {path}")
    return data


def ensure_admin(db: Session) -> User:
    admin = db.get(User, ADMIN_ID)
    if admin:
        return admin
    by_email = db.query(User).filter(User.email == ADMIN_EMAIL).first()
    if by_email:
        # Re-key is risky; keep existing and warn if id differs
        if by_email.id != ADMIN_ID:
            logger.warning(
                "Admin %s exists with id %s (expected %s). Using existing id for audits.",
                ADMIN_EMAIL,
                by_email.id,
                ADMIN_ID,
            )
        return by_email
    admin = User(
        id=ADMIN_ID,
        email=ADMIN_EMAIL,
        hashed_password=hash_password(ADMIN_PASSWORD),
        role=Role.ADMIN,
        first_name="EatWell",
        last_name="Admin",
        profile_completed=True,
        times_visited=0,
        provider="password",
        creation_source="ADMIN",
    )
    db.add(admin)
    db.flush()
    logger.info("Created migration admin %s / %s", ADMIN_EMAIL, ADMIN_PASSWORD)
    return admin


def run(
    *,
    exports_dir: Path,
    storage_export: Path,
    uploads_dir: Path,
    id_map_path: Path,
) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    Base.metadata.create_all(bind=engine)
    ids = IdMap(id_map_path)
    assets = AssetStore(storage_export, uploads_dir)

    skills = _load_json(exports_dir / "skills.json")
    tips = _load_json(exports_dir / "tips.json")
    recipes = _load_json(exports_dir / "recipes.json")
    programs = _load_json(exports_dir / "programs.json")
    users = _load_json(exports_dir / "users.json")
    # codes.json intentionally skipped

    with Session(engine) as db:
        admin = ensure_admin(db)
        set_admin_id(admin.id)
        db.commit()

        seed_skills(db, skills, ids, assets)
        seed_tips(db, tips, ids, assets)
        seed_recipes(db, recipes, ids, assets)
        # Users before programs so program_clients FKs resolve
        seed_users(db, users, ids)
        seed_programs(db, programs, ids)
        seed_program_clients_again(db, programs, ids)
        seed_enrollments(db, programs, ids)
        seed_engagement(db, users, ids)
        db.commit()
        ids.save()

    logger.info(
        "Asset summary: copied=%s decoded_base64=%s missing=%s",
        assets.copied,
        assets.decoded,
        len(assets.missing),
    )
    if assets.missing:
        logger.warning("Missing files (first 20): %s", assets.missing[:20])
    logger.info("ID map written to %s", id_map_path)
    logger.info("Migration complete.")


def main(argv: list[str] | None = None) -> None:
    settings = get_settings()
    default_exports = _repo_exports_default()
    parser = argparse.ArgumentParser(description="Migrate Firestore exports into EatWell DB")
    parser.add_argument(
        "--exports",
        type=Path,
        default=default_exports,
        help="Directory containing recipes.json, users.json, …",
    )
    parser.add_argument(
        "--storage-export",
        type=Path,
        default=None,
        help="Directory with exported images/PDFs (default: <exports>/storage-export)",
    )
    parser.add_argument(
        "--uploads",
        type=Path,
        default=Path(settings.uploads_dir),
        help="Backend uploads root (default: settings.uploads_dir)",
    )
    parser.add_argument(
        "--id-map",
        type=Path,
        default=None,
        help="Path to persist old→new UUID map (default: <exports>/.id_map.json)",
    )
    args = parser.parse_args(argv)
    exports_dir = args.exports.resolve()
    storage = (args.storage_export or (exports_dir / "storage-export")).resolve()
    uploads = args.uploads.resolve()
    id_map = (args.id_map or (exports_dir / ".id_map.json")).resolve()

    if not exports_dir.is_dir():
        raise SystemExit(f"Exports directory not found: {exports_dir}")
    if not storage.is_dir():
        raise SystemExit(f"storage-export directory not found: {storage}")

    run(
        exports_dir=exports_dir,
        storage_export=storage,
        uploads_dir=uploads,
        id_map_path=id_map,
    )


if __name__ == "__main__":
    main(sys.argv[1:])

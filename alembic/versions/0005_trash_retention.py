"""Add soft-delete columns for skills/tips and deleted_by_user_id for recipes.

Revision ID: 0005_trash_retention
Revises: 0004_activity_audit
Create Date: 2026-07-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0005_trash_retention"
down_revision = "0004_activity_audit"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    cols = {c["name"] for c in inspect(bind).get_columns(table)}
    return column in cols


def upgrade() -> None:
    # recipes: add deleted_by_user_id
    with op.batch_alter_table("recipes") as batch:
        if not _has_column("recipes", "deleted_by_user_id"):
            batch.add_column(
                sa.Column("deleted_by_user_id", sa.String(length=36), nullable=True)
            )

    bind = op.get_bind()
    existing_fks = {fk["name"] for fk in inspect(bind).get_foreign_keys("recipes")}
    if "fk_recipes_deleted_by" not in existing_fks:
        with op.batch_alter_table("recipes") as batch:
            batch.create_foreign_key(
                "fk_recipes_deleted_by",
                "users",
                ["deleted_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )

    # skills: add deleted_at + deleted_by_user_id
    with op.batch_alter_table("skills") as batch:
        if not _has_column("skills", "deleted_at"):
            batch.add_column(
                sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True)
            )
        if not _has_column("skills", "deleted_by_user_id"):
            batch.add_column(
                sa.Column("deleted_by_user_id", sa.String(length=36), nullable=True)
            )

    existing_fks = {fk["name"] for fk in inspect(bind).get_foreign_keys("skills")}
    if "fk_skills_deleted_by" not in existing_fks:
        with op.batch_alter_table("skills") as batch:
            batch.create_foreign_key(
                "fk_skills_deleted_by",
                "users",
                ["deleted_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )

    # tips: add deleted_at + deleted_by_user_id
    with op.batch_alter_table("tips") as batch:
        if not _has_column("tips", "deleted_at"):
            batch.add_column(
                sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True)
            )
        if not _has_column("tips", "deleted_by_user_id"):
            batch.add_column(
                sa.Column("deleted_by_user_id", sa.String(length=36), nullable=True)
            )

    existing_fks = {fk["name"] for fk in inspect(bind).get_foreign_keys("tips")}
    if "fk_tips_deleted_by" not in existing_fks:
        with op.batch_alter_table("tips") as batch:
            batch.create_foreign_key(
                "fk_tips_deleted_by",
                "users",
                ["deleted_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )


def downgrade() -> None:
    bind = op.get_bind()

    for table in ("tips", "skills"):
        fks = {fk["name"] for fk in inspect(bind).get_foreign_keys(table)}
        with op.batch_alter_table(table) as batch:
            if f"fk_{table}_deleted_by" in fks:
                batch.drop_constraint(f"fk_{table}_deleted_by", type_="foreignkey")
            if _has_column(table, "deleted_by_user_id"):
                batch.drop_column("deleted_by_user_id")
            if _has_column(table, "deleted_at"):
                batch.drop_column("deleted_at")

    fks = {fk["name"] for fk in inspect(bind).get_foreign_keys("recipes")}
    with op.batch_alter_table("recipes") as batch:
        if "fk_recipes_deleted_by" in fks:
            batch.drop_constraint("fk_recipes_deleted_by", type_="foreignkey")
        if _has_column("recipes", "deleted_by_user_id"):
            batch.drop_column("deleted_by_user_id")

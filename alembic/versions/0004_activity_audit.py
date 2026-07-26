"""Add audit fields and activity_logs table.

Revision ID: 0004_activity_audit
Revises: 0003_program_recipe_multi_week
Create Date: 2026-07-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0004_activity_audit"
down_revision = "0003_program_recipe_multi_week"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    cols = {c["name"] for c in inspect(bind).get_columns(table)}
    return column in cols


def _has_table(table: str) -> bool:
    bind = op.get_bind()
    return table in inspect(bind).get_table_names()


def _add_audit_cols(table: str, *, with_updated_at: bool = False) -> None:
    with op.batch_alter_table(table) as batch:
        if not _has_column(table, "created_by_user_id"):
            batch.add_column(sa.Column("created_by_user_id", sa.String(length=36), nullable=True))
        if not _has_column(table, "updated_by_user_id"):
            batch.add_column(sa.Column("updated_by_user_id", sa.String(length=36), nullable=True))
        if with_updated_at and not _has_column(table, "updated_at"):
            batch.add_column(
                sa.Column(
                    "updated_at",
                    sa.DateTime(timezone=True),
                    nullable=True,
                    server_default=sa.text("CURRENT_TIMESTAMP"),
                )
            )


def _ensure_audit_fks(table: str) -> None:
    bind = op.get_bind()
    existing = {fk["name"] for fk in inspect(bind).get_foreign_keys(table)}
    with op.batch_alter_table(table) as batch:
        created_name = f"fk_{table}_created_by"
        updated_name = f"fk_{table}_updated_by"
        if created_name not in existing:
            batch.create_foreign_key(
                created_name,
                "users",
                ["created_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )
        if updated_name not in existing:
            batch.create_foreign_key(
                updated_name,
                "users",
                ["updated_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )


def upgrade() -> None:
    for table, with_updated_at in (
        ("recipes", False),
        ("programs", True),
        ("skills", True),
        ("tips", True),
        ("users", False),
    ):
        _add_audit_cols(table, with_updated_at=with_updated_at)
        _ensure_audit_fks(table)

    if not _has_table("activity_logs"):
        op.create_table(
            "activity_logs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("actor_user_id", sa.String(length=36), nullable=True),
            sa.Column("action", sa.String(length=64), nullable=False),
            sa.Column("entity_type", sa.String(length=64), nullable=False),
            sa.Column("entity_id", sa.String(length=36), nullable=False),
            sa.Column("summary", sa.String(length=512), nullable=True),
            sa.Column("meta", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        )

    bind = op.get_bind()
    indexes = {ix["name"] for ix in inspect(bind).get_indexes("activity_logs")}
    if "ix_activity_logs_entity" not in indexes:
        op.create_index("ix_activity_logs_entity", "activity_logs", ["entity_type", "entity_id"])
    if "ix_activity_logs_actor" not in indexes:
        op.create_index("ix_activity_logs_actor", "activity_logs", ["actor_user_id"])
    if "ix_activity_logs_created_at" not in indexes:
        op.create_index("ix_activity_logs_created_at", "activity_logs", ["created_at"])


def downgrade() -> None:
    bind = op.get_bind()
    if _has_table("activity_logs"):
        indexes = {ix["name"] for ix in inspect(bind).get_indexes("activity_logs")}
        for name in (
            "ix_activity_logs_created_at",
            "ix_activity_logs_actor",
            "ix_activity_logs_entity",
        ):
            if name in indexes:
                op.drop_index(name, table_name="activity_logs")
        op.drop_table("activity_logs")

    for table, with_updated_at in (
        ("users", False),
        ("tips", True),
        ("skills", True),
        ("programs", True),
        ("recipes", False),
    ):
        fks = {fk["name"] for fk in inspect(bind).get_foreign_keys(table)}
        with op.batch_alter_table(table) as batch:
            if f"fk_{table}_created_by" in fks:
                batch.drop_constraint(f"fk_{table}_created_by", type_="foreignkey")
            if f"fk_{table}_updated_by" in fks:
                batch.drop_constraint(f"fk_{table}_updated_by", type_="foreignkey")
            if _has_column(table, "created_by_user_id"):
                batch.drop_column("created_by_user_id")
            if _has_column(table, "updated_by_user_id"):
                batch.drop_column("updated_by_user_id")
            if with_updated_at and _has_column(table, "updated_at"):
                batch.drop_column("updated_at")

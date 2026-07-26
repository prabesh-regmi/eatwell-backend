"""Add user_guide_progress for scalable product tours.

Revision ID: 0006_user_guide_progress
Revises: 0005_trash_retention
Create Date: 2026-07-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0006_user_guide_progress"
down_revision = "0005_trash_retention"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "user_guide_progress" in tables:
        return

    op.create_table(
        "user_guide_progress",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("guide_key", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "guide_key", name="uq_user_guide_key"),
    )
    op.create_index(
        op.f("ix_user_guide_progress_user_id"),
        "user_guide_progress",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "user_guide_progress" not in tables:
        return
    op.drop_index(op.f("ix_user_guide_progress_user_id"), table_name="user_guide_progress")
    op.drop_table("user_guide_progress")

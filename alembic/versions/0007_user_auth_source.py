"""Add user provider and creation_source columns.

Revision ID: 0007_user_auth_source
Revises: 0006_user_guide_progress
Create Date: 2026-07-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0007_user_auth_source"
down_revision = "0006_user_guide_progress"
branch_labels = None
depends_on = None


def _has_column(bind, table: str, column: str) -> bool:
    cols = {c["name"] for c in inspect(bind).get_columns(table)}
    return column in cols


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "users" not in tables:
        return

    if not _has_column(bind, "users", "provider"):
        op.add_column(
            "users",
            sa.Column("provider", sa.String(length=64), nullable=False, server_default="password"),
        )
        op.alter_column("users", "provider", server_default=None)

    if not _has_column(bind, "users", "creation_source"):
        op.add_column(
            "users",
            sa.Column(
                "creation_source",
                sa.String(length=32),
                nullable=False,
                server_default="INVITE",
            ),
        )
        op.alter_column("users", "creation_source", server_default=None)


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "users" not in tables:
        return
    if _has_column(bind, "users", "creation_source"):
        op.drop_column("users", "creation_source")
    if _has_column(bind, "users", "provider"):
        op.drop_column("users", "provider")

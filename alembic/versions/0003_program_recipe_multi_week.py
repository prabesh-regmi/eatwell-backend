"""Allow the same recipe on a program in multiple weeks.

Revision ID: 0003_program_recipe_multi_week
Revises: 0002_open_invites
Create Date: 2026-07-15
"""

from __future__ import annotations

from alembic import op

revision = "0003_program_recipe_multi_week"
down_revision = "0002_open_invites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("program_recipes") as batch:
        batch.drop_constraint("uq_program_recipe", type_="unique")


def downgrade() -> None:
    with op.batch_alter_table("program_recipes") as batch:
        batch.create_unique_constraint("uq_program_recipe", ["program_id", "recipe_id"])

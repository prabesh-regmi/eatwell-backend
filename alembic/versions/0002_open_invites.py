"""open invitations

Revision ID: 0002_open_invites
Revises: 0001_initial
Create Date: 2026-07-15
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_open_invites"
down_revision: Union[str, Sequence[str], None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("invitations") as batch_op:
        batch_op.add_column(
            sa.Column("kind", sa.String(length=16), nullable=False, server_default="email")
        )
        batch_op.add_column(
            sa.Column("max_uses", sa.Integer(), nullable=False, server_default="1")
        )
        batch_op.add_column(
            sa.Column("use_count", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.add_column(sa.Column("redeem_token", sa.String(length=128), nullable=True))
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=320),
            nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table("invitations") as batch_op:
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=320),
            nullable=False,
        )
        batch_op.drop_column("redeem_token")
        batch_op.drop_column("use_count")
        batch_op.drop_column("max_uses")
        batch_op.drop_column("kind")

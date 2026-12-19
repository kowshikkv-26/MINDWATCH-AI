"""Persist assistant context with each reply.

Revision ID: 8b6c0d1e2f34
Revises: 71bd3059295f
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "8b6c0d1e2f34"
down_revision: Union[str, Sequence[str], None] = "71bd3059295f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("conversation_messages", sa.Column("context_json", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("conversation_messages", "context_json")

"""add_source_tracking_for_nlp_analysis

Revision ID: 31117f55b70e
Revises: 8b6c0d1e2f34
Create Date: 2026-09-26 19:11:02.407625

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '31117f55b70e'
down_revision: Union[str, Sequence[str], None] = '8b6c0d1e2f34'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('nlp_analyses') as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('source_type', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('source_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('conversation_message_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_nlp_analyses_source_id'), ['source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_nlp_analyses_source_type'), ['source_type'], unique=False)
        batch_op.create_index(batch_op.f('ix_nlp_analyses_user_id'), ['user_id'], unique=False)
        batch_op.create_foreign_key('fk_nlp_analyses_conv_msg_id', 'conversation_messages', ['conversation_message_id'], ['id'])
        batch_op.create_foreign_key('fk_nlp_analyses_user_id', 'users', ['user_id'], ['id'])
        
    with op.batch_alter_table('user_settings') as batch_op:
        batch_op.add_column(sa.Column('include_ai_in_analytics', sa.Boolean(), nullable=True, default=False))

    op.execute("UPDATE nlp_analyses SET source_type = 'journal', source_id = journal_entry_id, user_id = (SELECT user_id FROM journal_entries WHERE journal_entries.id = nlp_analyses.journal_entry_id)")
    op.execute("UPDATE user_settings SET include_ai_in_analytics = FALSE")


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('user_settings') as batch_op:
        batch_op.drop_column('include_ai_in_analytics')

    with op.batch_alter_table('nlp_analyses') as batch_op:
        batch_op.drop_constraint('fk_nlp_analyses_conv_msg_id', type_='foreignkey')
        batch_op.drop_constraint('fk_nlp_analyses_user_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_nlp_analyses_user_id'))
        batch_op.drop_index(batch_op.f('ix_nlp_analyses_source_type'))
        batch_op.drop_index(batch_op.f('ix_nlp_analyses_source_id'))
        batch_op.drop_column('conversation_message_id')
        batch_op.drop_column('source_id')
        batch_op.drop_column('source_type')
        batch_op.drop_column('user_id')


"""add_content_origin_and_version

Revision ID: 400e404884c9
Revises: 31117f55b70e
Create Date: 2026-09-26 19:36:01.092526

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '400e404884c9'
down_revision: Union[str, Sequence[str], None] = '31117f55b70e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('nlp_analyses', sa.Column('source_reference', sa.String(), nullable=True))
    op.add_column('nlp_analyses', sa.Column('content_origin', sa.String(), server_default='USER_AUTHORED', nullable=True))
    op.add_column('nlp_analyses', sa.Column('analysis_version', sa.String(), server_default='v1', nullable=True))
    
    op.create_index(op.f('ix_nlp_analyses_source_reference'), 'nlp_analyses', ['source_reference'], unique=False)
    op.create_index(op.f('ix_nlp_analyses_content_origin'), 'nlp_analyses', ['content_origin'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_nlp_analyses_content_origin'), table_name='nlp_analyses')
    op.drop_index(op.f('ix_nlp_analyses_source_reference'), table_name='nlp_analyses')
    
    op.drop_column('nlp_analyses', 'analysis_version')
    op.drop_column('nlp_analyses', 'content_origin')
    op.drop_column('nlp_analyses', 'source_reference')

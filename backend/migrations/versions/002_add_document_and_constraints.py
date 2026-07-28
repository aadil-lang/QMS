"""Add document and constraints

Revision ID: 002
Revises: 001
Create Date: 2026-07-28 11:58:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create documents table
    op.create_table('documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('storage_path', sa.String(length=1000), nullable=False),
        sa.Column('checksum', sa.String(length=64), nullable=True),
        sa.Column('uploaded_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Add check constraint to complaints.ai_confidence
    op.create_check_constraint(
        'chk_ai_confidence_range',
        'complaints',
        'ai_confidence >= 0.0 AND ai_confidence <= 1.0'
    )
    
    # ai_risk was already string, we just treat it as Severity Enum now.
    # We can leave the column as VARCHAR in DB, SQLAlchemy will map the Enum to string.


def downgrade() -> None:
    op.drop_constraint('chk_ai_confidence_range', 'complaints', type_='check')
    op.drop_table('documents')

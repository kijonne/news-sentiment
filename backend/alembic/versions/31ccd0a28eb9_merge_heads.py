"""merge heads

Revision ID: 31ccd0a28eb9
Revises: 1a2b3c4d5e6f_add_consent_fields, b7e9a2d4c8f1
Create Date: 2026-10-25 21:11:11.056656

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '31ccd0a28eb9'
down_revision = ('1a2b3c4d5e6f_add_consent_fields', 'b7e9a2d4c8f1')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
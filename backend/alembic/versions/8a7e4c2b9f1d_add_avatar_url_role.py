"""Add avatar_url and role to users

Revision ID: 8a7e4c2b9f1d
Revises: 044166bc81c4
Create Date: 2026-09-19 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '8a7e4c2b9f1d'
down_revision = '044166bc81c4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('avatar_url', sa.String(length=1000), nullable=True))
    op.add_column('users', sa.Column('role', sa.String(length=50), server_default='analyst', nullable=False))


def downgrade() -> None:
    op.drop_column('users', 'role')
    op.drop_column('users', 'avatar_url')

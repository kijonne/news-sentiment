"""Add consent fields to users and consent_logs table

Revision ID: 1a2b3c4d5e6f_add_consent_fields
Revises: 8a7e4c2b9f1d
Create Date: 2026-09-19 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '1a2b3c4d5e6f_add_consent_fields'
down_revision = '8a7e4c2b9f1d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('privacy_policy_accepted', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('privacy_policy_version', sa.String(length=20), nullable=False, server_default=''))
    op.add_column('users', sa.Column('privacy_policy_accepted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('terms_accepted', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('terms_version', sa.String(length=20), nullable=False, server_default=''))
    op.add_column('users', sa.Column('terms_accepted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('telegram_notifications_enabled', sa.Boolean(), nullable=False, server_default='0'))

    op.create_table(
        'consent_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('consent_type', sa.String(length=50), nullable=False),
        sa.Column('action', sa.String(length=50), nullable=False),
        sa.Column('version', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_consent_logs_user_created', 'consent_logs', ['user_id', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_consent_logs_user_created', table_name='consent_logs')
    op.drop_table('consent_logs')

    op.drop_column('users', 'telegram_notifications_enabled')
    op.drop_column('users', 'terms_accepted_at')
    op.drop_column('users', 'terms_version')
    op.drop_column('users', 'terms_accepted')
    op.drop_column('users', 'privacy_policy_accepted_at')
    op.drop_column('users', 'privacy_policy_version')
    op.drop_column('users', 'privacy_policy_accepted')

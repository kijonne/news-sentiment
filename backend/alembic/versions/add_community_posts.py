"""add community posts

Revision ID: b7e9a2d4c8f1
Revises: 044166bc81c4
Create Date: 2026-10-24 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'b7e9a2d4c8f1'
down_revision = '044166bc81c4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    post_status = postgresql.ENUM('draft', 'pending', 'published', 'rejected', name='post_status', create_type=False)
    post_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'community_posts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('slug', sa.String(length=500), nullable=True),
        sa.Column('excerpt', sa.Text(), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('image_url', sa.String(length=1000), nullable=True),
        sa.Column('tags', sa.Text(), nullable=True),
        sa.Column('status', post_status, nullable=False, server_default='pending'),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('views_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('likes_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('comments_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_featured', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['author_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_community_posts_id'), 'community_posts', ['id'], unique=False)
    op.create_index(op.f('ix_community_posts_slug'), 'community_posts', ['slug'], unique=False)
    op.create_index(op.f('ix_community_posts_status'), 'community_posts', ['status'], unique=False)
    op.create_index(op.f('ix_community_posts_author_id'), 'community_posts', ['author_id'], unique=False)
    op.create_index(op.f('ix_community_posts_published_at'), 'community_posts', ['published_at'], unique=False)
    op.create_index('ix_community_posts_status_published', 'community_posts', ['status', 'published_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_community_posts_status_published', table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_published_at'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_author_id'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_status'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_slug'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_id'), table_name='community_posts')
    op.drop_table('community_posts')
    post_status = postgresql.ENUM(name='post_status')
    post_status.drop(op.get_bind(), checkfirst=True)

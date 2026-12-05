"""New schema from explanatory note (пояснительная записка)

Revision ID: 20241202_new_schema
Revises: 31ccd0a28eb9
Create Date: 2024-12-02

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import text
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '20241202_new_schema'
down_revision = '31ccd0a28eb9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    
    # ============================================================
    # 1. CREATE NEW ENUMS
    # ============================================================
    # Enums will be created implicitly via column definitions with create_constraint=True
    # But we need to create them explicitly for the downgrade to work cleanly
    op.execute("CREATE TYPE sentiment_label AS ENUM ('positive', 'neutral', 'negative')")
    op.execute("CREATE TYPE user_article_type AS ENUM ('article', 'review', 'critique')")
    op.execute("CREATE TYPE user_article_status AS ENUM ('draft', 'pending', 'approved', 'rejected')")
    op.execute("CREATE TYPE complaint_status AS ENUM ('new', 'in_review', 'accepted', 'rejected')")
    
    # ============================================================
    # 2. CREATE NEW TABLES (in dependency order)
    # ============================================================
    
    # roles
    op.create_table(
        'roles',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.String(50), nullable=False, unique=True),
        sa.PrimaryKeyConstraint('id', name='roles_pkey')
    )
    
    # categories
    op.create_table(
        'categories',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('slug', sa.String(100), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='categories_pkey')
    )
    
    # scraping_logs
    op.create_table(
        'scraping_logs',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('source_id', sa.BigInteger(), nullable=True),
        sa.Column('status', sa.String(30), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('articles_found', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('articles_created', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['news_sources.id'], ondelete='SET NULL', name='scraping_logs_source_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='scraping_logs_pkey'),
        sa.CheckConstraint('articles_found >= 0', name='scraping_logs_articles_found_check'),
        sa.CheckConstraint('articles_created >= 0', name='scraping_logs_articles_created_check'),
        sa.CheckConstraint('finished_at IS NULL OR finished_at >= started_at', name='scraping_logs_finished_at_check')
    )
    op.create_index('ix_scraping_logs_source_id', 'scraping_logs', ['source_id'])
    op.create_index('ix_scraping_logs_status', 'scraping_logs', ['status'])
    op.create_index('ix_scraping_logs_started_at', 'scraping_logs', ['started_at'])
    
    # currency_rates
    op.create_table(
        'currency_rates',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('currency_code', sa.String(3), nullable=False),
        sa.Column('rate', sa.Numeric(18, 8), nullable=False),
        sa.Column('rate_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source', sa.String(100), nullable=False, server_default='CBR'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='currency_rates_pkey'),
        sa.CheckConstraint('rate > 0', name='currency_rates_rate_check')
    )
    op.create_index('ix_currency_rates_currency_code_rate_date', 'currency_rates', ['currency_code', 'rate_date'], unique=True)
    op.create_index('ix_currency_rates_rate_date', 'currency_rates', ['rate_date'])
    
    # ============================================================
    # 3. MODIFY EXISTING TABLES
    # ============================================================
    
    # 3.1 users - add new columns first
    op.add_column('users', sa.Column('role_id', sa.BigInteger(), nullable=True))
    op.add_column('users', sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('password_changed_at', sa.DateTime(timezone=True), nullable=True))
    
    # 3.2 articles - add category_id
    op.add_column('articles', sa.Column('category_id', sa.BigInteger(), nullable=True))
    op.create_index('ix_articles_category_id', 'articles', ['category_id'])
    op.create_foreign_key('articles_category_id_fkey', 'articles', 'categories', ['category_id'], ['id'], ondelete='SET NULL')
    
    # 3.3 news_sources - no changes needed (already matches)
    
    # 3.4 consent_logs - add composite index
    op.create_index('ix_consent_logs_user_type_created', 'consent_logs', ['user_id', 'consent_type', 'created_at'])
    
    # ============================================================
    # 4. CREATE DEPENDENT TABLES (need users, categories, articles)
    # ============================================================
    
    # user_articles (replaces community_posts)
    op.create_table(
        'user_articles',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('author_id', sa.BigInteger(), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('url', sa.String(1000), nullable=True),
        sa.Column('type', sa.Enum('article', 'review', 'critique', name='user_article_type', create_constraint=False), nullable=False),
        sa.Column('status', sa.Enum('draft', 'pending', 'approved', 'rejected', name='user_article_status', create_constraint=False), nullable=False, server_default='draft'),
        sa.Column('category_id', sa.BigInteger(), nullable=True),
        sa.Column('moderator_id', sa.BigInteger(), nullable=True),
        sa.Column('moderation_comment', sa.Text(), nullable=True),
        sa.Column('moderated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sentiment_score', sa.Numeric(5, 4), nullable=True),
        sa.Column('sentiment_label', sa.Enum('positive', 'neutral', 'negative', name='sentiment_label', create_constraint=False), nullable=True),
        sa.Column('sentiment_confidence', sa.Numeric(5, 4), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['author_id'], ['users.id'], ondelete='CASCADE', name='user_articles_author_id_fkey'),
        sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='SET NULL', name='user_articles_category_id_fkey'),
        sa.ForeignKeyConstraint(['moderator_id'], ['users.id'], ondelete='SET NULL', name='user_articles_moderator_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='user_articles_pkey'),
        sa.CheckConstraint('sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)', name='user_articles_sentiment_score_check'),
        sa.CheckConstraint('sentiment_confidence IS NULL OR (sentiment_confidence >= 0 AND sentiment_confidence <= 1)', name='user_articles_sentiment_confidence_check')
    )
    op.create_index('ix_user_articles_status', 'user_articles', ['status'])
    op.create_index('ix_user_articles_author_id', 'user_articles', ['author_id'])
    op.create_index('ix_user_articles_category_id', 'user_articles', ['category_id'])
    op.create_index('ix_user_articles_moderator_id', 'user_articles', ['moderator_id'])
    op.create_index('ix_user_articles_published_at', 'user_articles', ['published_at'])
    op.create_index('ix_user_articles_url', 'user_articles', ['url'], unique=True)
    
    # comments
    op.create_table(
        'comments',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('user_article_id', sa.BigInteger(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='comments_user_id_fkey'),
        sa.ForeignKeyConstraint(['user_article_id'], ['user_articles.id'], ondelete='CASCADE', name='comments_user_article_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='comments_pkey')
    )
    op.create_index('ix_comments_user_article_id', 'comments', ['user_article_id'])
    op.create_index('ix_comments_user_id', 'comments', ['user_id'])
    
    # likes
    op.create_table(
        'likes',
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('user_article_id', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='likes_user_id_fkey'),
        sa.ForeignKeyConstraint(['user_article_id'], ['user_articles.id'], ondelete='CASCADE', name='likes_user_article_id_fkey'),
        sa.PrimaryKeyConstraint('user_id', 'user_article_id', name='likes_pkey')
    )
    op.create_index('ix_likes_user_article_id', 'likes', ['user_article_id'])
    
    # complaints
    op.create_table(
        'complaints',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('article_id', sa.BigInteger(), nullable=True),
        sa.Column('user_article_id', sa.BigInteger(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.Enum('new', 'in_review', 'accepted', 'rejected', name='complaint_status', create_constraint=False), nullable=False, server_default='new'),
        sa.Column('moderator_id', sa.BigInteger(), nullable=True),
        sa.Column('resolution', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='complaints_user_id_fkey'),
        sa.ForeignKeyConstraint(['article_id'], ['articles.id'], ondelete='CASCADE', name='complaints_article_id_fkey'),
        sa.ForeignKeyConstraint(['user_article_id'], ['user_articles.id'], ondelete='CASCADE', name='complaints_user_article_id_fkey'),
        sa.ForeignKeyConstraint(['moderator_id'], ['users.id'], ondelete='SET NULL', name='complaints_moderator_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='complaints_pkey'),
        sa.CheckConstraint('((article_id IS NOT NULL)::int + (user_article_id IS NOT NULL)::int) = 1', name='complaints_one_target_check')
    )
    op.create_index('ix_complaints_status', 'complaints', ['status'])
    op.create_index('ix_complaints_user_id', 'complaints', ['user_id'])
    op.create_index('ix_complaints_moderator_id', 'complaints', ['moderator_id'])
    
    # sentiment_analysis
    op.create_table(
        'sentiment_analysis',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('article_id', sa.BigInteger(), nullable=True),
        sa.Column('user_article_id', sa.BigInteger(), nullable=True),
        sa.Column('model_name', sa.String(255), nullable=False),
        sa.Column('model_version', sa.String(100), nullable=True),
        sa.Column('sentiment_score', sa.Numeric(5, 4), nullable=False),
        sa.Column('sentiment_label', sa.Enum('positive', 'neutral', 'negative', name='sentiment_label', create_constraint=False), nullable=False),
        sa.Column('confidence', sa.Numeric(5, 4), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('analyzed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['article_id'], ['articles.id'], ondelete='CASCADE', name='sentiment_analysis_article_id_fkey'),
        sa.ForeignKeyConstraint(['user_article_id'], ['user_articles.id'], ondelete='CASCADE', name='sentiment_analysis_user_article_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='sentiment_analysis_pkey'),
        sa.CheckConstraint('((article_id IS NOT NULL)::int + (user_article_id IS NOT NULL)::int) = 1', name='sentiment_analysis_one_target_check'),
        sa.CheckConstraint('sentiment_score >= -1 AND sentiment_score <= 1', name='sentiment_analysis_score_check'),
        sa.CheckConstraint('confidence IS NULL OR (confidence >= 0 AND confidence <= 1)', name='sentiment_analysis_confidence_check')
    )
    op.create_index('ix_sentiment_analysis_article_id', 'sentiment_analysis', ['article_id'])
    op.create_index('ix_sentiment_analysis_user_article_id', 'sentiment_analysis', ['user_article_id'])
    op.create_index('ix_sentiment_analysis_model_name', 'sentiment_analysis', ['model_name'])
    op.create_index('ix_sentiment_analysis_analyzed_at', 'sentiment_analysis', ['analyzed_at'])
    op.create_index('ix_sentiment_analysis_is_current', 'sentiment_analysis', ['is_current'])
    
    # ============================================================
    # 5. ADD FOREIGN KEYS FOR USERS
    # ============================================================
    op.create_foreign_key('users_role_id_fkey', 'users', 'roles', ['role_id'], ['id'], ondelete='RESTRICT')
    
    # ============================================================
    # 6. SEED ROLES
    # ============================================================
    op.execute("""
        INSERT INTO roles (id, name) VALUES 
        (1, 'unauthorized'),
        (2, 'authorized'),
        (3, 'contributor'),
        (4, 'moderator'),
        (5, 'admin')
        ON CONFLICT (id) DO NOTHING
    """)
    
    # ============================================================
    # 7. SEED CATEGORIES
    # ============================================================
    op.execute("""
        INSERT INTO categories (id, name, slug) VALUES
        (1, 'Экономика', 'economy'),
        (2, 'Технологии и ИИ', 'tech-ai'),
        (3, 'Политика', 'politics'),
        (4, 'Общество', 'society'),
        (5, 'Спорт', 'sports'),
        (6, 'Культура', 'culture'),
        (7, 'Наука', 'science'),
        (8, 'Мир', 'world'),
        (9, 'Бизнес', 'business'),
        (10, 'Авто', 'auto')
        ON CONFLICT (id) DO NOTHING
    """)
    
    # ============================================================
    # 8. MIGRATE DATA
    # ============================================================
    
    # 8.1 Migrate users: map old role strings to role_id
    op.execute("""
        UPDATE users SET role_id = CASE 
            WHEN role = 'admin' THEN 5
            WHEN role = 'analyst' THEN 2
            WHEN role = 'editor' THEN 3
            WHEN role = 'user' THEN 2
            ELSE 2
        END
    """)
    
    # Make role_id NOT NULL after migration
    op.alter_column('users', 'role_id', nullable=False)
    
    # 8.2 Migrate community_posts → user_articles
    op.execute("""
        INSERT INTO user_articles (
            id, author_id, title, content, summary, url, type, status,
            category_id, moderator_id, moderation_comment, moderated_at,
            sentiment_score, sentiment_label, sentiment_confidence,
            published_at, deleted_at, created_at, updated_at
        )
        SELECT 
            id, author_id, title, content, excerpt as summary, slug as url,
            CASE 
                WHEN tags ILIKE '%review%' OR tags ILIKE '%обзор%' THEN 'review'::user_article_type
                WHEN tags ILIKE '%critique%' OR tags ILIKE '%критик%' THEN 'critique'::user_article_type
                ELSE 'article'::user_article_type
            END as type,
            CASE status
                WHEN 'published' THEN 'approved'::user_article_status
                WHEN 'pending' THEN 'pending'::user_article_status
                WHEN 'draft' THEN 'draft'::user_article_status
                WHEN 'rejected' THEN 'rejected'::user_article_status
                ELSE 'draft'::user_article_status
            END as status,
            NULL as category_id,
            NULL as moderator_id,
            NULL as moderation_comment,
            CASE WHEN status = 'published' THEN published_at ELSE NULL END as moderated_at,
            NULL as sentiment_score,
            NULL as sentiment_label,
            NULL as sentiment_confidence,
            published_at,
            NULL as deleted_at,
            created_at,
            updated_at
        FROM community_posts
    """)
    
    # 8.3 Migrate articles sentiment data → sentiment_analysis
    op.execute("""
        INSERT INTO sentiment_analysis (
            article_id, model_name, model_version, sentiment_score, sentiment_label, confidence, is_current, analyzed_at
        )
        SELECT 
            id as article_id,
            'rubert-tiny2' as model_name,
            '1.0' as model_version,
            sentiment_score::numeric(5,4),
            CASE 
                WHEN sentiment_label = 'POSITIVE' THEN 'positive'::sentiment_label
                WHEN sentiment_label = 'NEGATIVE' THEN 'negative'::sentiment_label
                WHEN sentiment_label = 'NEUTRAL' THEN 'neutral'::sentiment_label
                ELSE 'neutral'::sentiment_label
            END as sentiment_label,
            sentiment_confidence::numeric(5,4),
            true as is_current,
            COALESCE(updated_at, created_at) as analyzed_at
        FROM articles
        WHERE sentiment_score IS NOT NULL OR sentiment_label IS NOT NULL
    """)
    
    # 8.4 Migrate user_articles sentiment data → sentiment_analysis
    op.execute("""
        INSERT INTO sentiment_analysis (
            user_article_id, model_name, model_version, sentiment_score, sentiment_label, confidence, is_current, analyzed_at
        )
        SELECT 
            id as user_article_id,
            'rubert-tiny2' as model_name,
            '1.0' as model_version,
            sentiment_score::numeric(5,4),
            CASE 
                WHEN sentiment_label = 'POSITIVE' THEN 'positive'::sentiment_label
                WHEN sentiment_label = 'NEGATIVE' THEN 'negative'::sentiment_label
                WHEN sentiment_label = 'NEUTRAL' THEN 'neutral'::sentiment_label
                ELSE 'neutral'::sentiment_label
            END as sentiment_label,
            sentiment_confidence::numeric(5,4),
            true as is_current,
            COALESCE(updated_at, created_at) as analyzed_at
        FROM user_articles
        WHERE sentiment_score IS NOT NULL OR sentiment_label IS NOT NULL
    """)
    
    # 8.5 Migrate market_indicators (currency category) → currency_rates
    op.execute("""
        INSERT INTO currency_rates (currency_code, rate, rate_date, source, created_at)
        SELECT 
            mi.currency as currency_code,
            mo.value as rate,
            mo.observed_at::date as rate_date,
            COALESCE(mo.source_name, 'CBR') as source,
            mo.fetched_at as created_at
        FROM market_indicators mi
        JOIN market_observations mo ON mo.indicator_id = mi.id
        WHERE mi.category = 'currency' 
          AND mi.currency IS NOT NULL 
          AND mi.currency IN ('RUB', 'USD', 'EUR', 'CNY')
          AND mo.value > 0
        ON CONFLICT (currency_code, rate_date) DO UPDATE SET
            rate = EXCLUDED.rate,
            source = EXCLUDED.source,
            created_at = EXCLUDED.created_at
    """)
    
    # 8.6 Create scraping_logs from recent scraper runs (if any data in scraper_service metrics)
    # This is a placeholder - real data would come from application logs
    # We'll skip auto-migration for scraping_logs as there's no persistent source
    
    # ============================================================
    # 9. DROP OLD COLUMNS AND TABLES
    # ============================================================
    
    # 9.1 Drop old columns from users
    op.drop_column('users', 'role')
    op.drop_column('users', 'is_superuser')
    op.drop_column('users', 'telegram_notifications_enabled')
    
    # 9.2 Drop old columns from articles (sentiment fields stay for backward compat but we have sentiment_analysis now)
    # Keep sentiment_score, sentiment_label, sentiment_confidence in articles for quick queries
    # But they are now redundant - we'll keep them for now
    
    # 9.3 Drop community_posts table
    op.drop_index('ix_community_posts_status_published', table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_published_at'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_author_id'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_status'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_slug'), table_name='community_posts')
    op.drop_index(op.f('ix_community_posts_id'), table_name='community_posts')
    op.drop_table('community_posts')
    op.execute("DROP TYPE IF EXISTS post_status")
    
    # 9.4 Drop market_indicators and market_observations
    op.drop_index('ix_market_obs_indicator_observed', table_name='market_observations')
    op.drop_table('market_observations')
    op.drop_index(op.f('ix_market_indicators_id'), table_name='market_indicators')
    op.drop_table('market_indicators')
    op.execute("DROP TYPE IF EXISTS market_category")
    
    # 9.5 Drop sentiment_logs (already dropped in previous migration but ensure)
    # Already dropped in 577eaa90822f
    
    # ============================================================
    # 10. ADD CHECK CONSTRAINTS TO EXISTING TABLES
    # ============================================================
    
    # articles checks
    op.create_check_constraint(
        'articles_sentiment_score_check',
        'articles',
        'sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)'
    )
    op.create_check_constraint(
        'articles_sentiment_confidence_check',
        'articles',
        'sentiment_confidence IS NULL OR (sentiment_confidence >= 0 AND sentiment_confidence <= 1)'
    )


def downgrade() -> None:
    bind = op.get_bind()
    
    # This is a destructive migration - downgrade is complex
    # We'll recreate the old structure as best as possible
    
    # 1. Recreate market_category enum
    op.execute("CREATE TYPE market_category AS ENUM ('currency', 'commodity', 'index')")
    
    # 2. Recreate market_indicators
    op.create_table(
        'market_indicators',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(50), nullable=False),
        sa.Column('display_name', sa.String(255), nullable=False),
        sa.Column('category', postgresql.ENUM('currency', 'commodity', 'index', name='market_category', create_type=False), nullable=False),
        sa.Column('unit', sa.String(50), nullable=True),
        sa.Column('currency', sa.String(10), nullable=True),
        sa.Column('source_name', sa.String(255), nullable=False),
        sa.Column('source_url', sa.String(1000), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name='market_indicators_pkey')
    )
    op.create_index(op.f('ix_market_indicators_id'), 'market_indicators', ['id'])
    
    # 3. Recreate market_observations
    op.create_table(
        'market_observations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('indicator_id', sa.Integer(), nullable=False),
        sa.Column('value', sa.Float(), nullable=False),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('source_name', sa.String(255), nullable=False),
        sa.Column('source_url', sa.String(1000), nullable=True),
        sa.Column('is_official', sa.Boolean(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['indicator_id'], ['market_indicators.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='market_observations_pkey')
    )
    op.create_index('ix_market_obs_indicator_observed', 'market_observations', ['indicator_id', 'observed_at'])
    
    # 4. Recreate post_status enum
    op.execute("CREATE TYPE post_status AS ENUM ('draft', 'pending', 'published', 'rejected')")
    
    # 5. Recreate community_posts
    op.create_table(
        'community_posts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('slug', sa.String(500), nullable=True),
        sa.Column('excerpt', sa.Text(), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('image_url', sa.String(1000), nullable=True),
        sa.Column('tags', sa.Text(), nullable=True),
        sa.Column('status', postgresql.ENUM('draft', 'pending', 'published', 'rejected', name='post_status', create_type=False), nullable=False, server_default='pending'),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('views_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('likes_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('comments_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_featured', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['author_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id', name='community_posts_pkey')
    )
    op.create_index(op.f('ix_community_posts_id'), 'community_posts', ['id'])
    op.create_index(op.f('ix_community_posts_slug'), 'community_posts', ['slug'])
    op.create_index(op.f('ix_community_posts_status'), 'community_posts', ['status'])
    op.create_index(op.f('ix_community_posts_author_id'), 'community_posts', ['author_id'])
    op.create_index(op.f('ix_community_posts_published_at'), 'community_posts', ['published_at'])
    op.create_index('ix_community_posts_status_published', 'community_posts', ['status', 'published_at'])
    
    # 6. Migrate user_articles back to community_posts (partial - lossy)
    op.execute("""
        INSERT INTO community_posts (
            id, title, slug, excerpt, content, image_url, tags, status,
            author_id, published_at, views_count, likes_count, comments_count,
            is_featured, created_at, updated_at
        )
        SELECT 
            id, title, url as slug, summary as excerpt, content, NULL as image_url,
            type as tags,
            CASE status
                WHEN 'approved' THEN 'published'::post_status
                WHEN 'pending' THEN 'pending'::post_status
                WHEN 'draft' THEN 'draft'::post_status
                WHEN 'rejected' THEN 'rejected'::post_status
                ELSE 'draft'::post_status
            END as status,
            author_id, published_at, 0, 0, 0, false, created_at, updated_at
        FROM user_articles
    """)
    
    # 7. Drop new tables
    op.drop_index('ix_sentiment_analysis_is_current', table_name='sentiment_analysis')
    op.drop_index('ix_sentiment_analysis_analyzed_at', table_name='sentiment_analysis')
    op.drop_index('ix_sentiment_analysis_model_name', table_name='sentiment_analysis')
    op.drop_index('ix_sentiment_analysis_user_article_id', table_name='sentiment_analysis')
    op.drop_index('ix_sentiment_analysis_article_id', table_name='sentiment_analysis')
    op.drop_table('sentiment_analysis')
    
    op.drop_index('ix_complaints_moderator_id', table_name='complaints')
    op.drop_index('ix_complaints_user_id', table_name='complaints')
    op.drop_index('ix_complaints_status', table_name='complaints')
    op.drop_table('complaints')
    
    op.drop_index('ix_likes_user_article_id', table_name='likes')
    op.drop_table('likes')
    
    op.drop_index('ix_comments_user_id', table_name='comments')
    op.drop_index('ix_comments_user_article_id', table_name='comments')
    op.drop_table('comments')
    
    op.drop_index('ix_user_articles_url', table_name='user_articles')
    op.drop_index('ix_user_articles_published_at', table_name='user_articles')
    op.drop_index('ix_user_articles_moderator_id', table_name='user_articles')
    op.drop_index('ix_user_articles_category_id', table_name='user_articles')
    op.drop_index('ix_user_articles_author_id', table_name='user_articles')
    op.drop_index('ix_user_articles_status', table_name='user_articles')
    op.drop_table('user_articles')
    
    op.drop_index('ix_currency_rates_rate_date', table_name='currency_rates')
    op.drop_index('ix_currency_rates_currency_code_rate_date', table_name='currency_rates')
    op.drop_table('currency_rates')
    
    op.drop_index('ix_scraping_logs_started_at', table_name='scraping_logs')
    op.drop_index('ix_scraping_logs_status', table_name='scraping_logs')
    op.drop_index('ix_scraping_logs_source_id', table_name='scraping_logs')
    op.drop_table('scraping_logs')
    
    op.drop_table('categories')
    op.drop_table('roles')
    
    # 8. Restore users columns
    op.add_column('users', sa.Column('telegram_notifications_enabled', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('role', sa.String(50), nullable=False, server_default='analyst'))
    
    # Restore role from role_id
    op.execute("""
        UPDATE users SET role = CASE 
            WHEN role_id = 5 THEN 'admin'
            WHEN role_id = 3 THEN 'editor'
            WHEN role_id IN (2, 1) THEN 'user'
            ELSE 'analyst'
        END
    """)
    
    op.drop_constraint('users_role_id_fkey', 'users', type_='foreignkey')
    op.drop_column('users', 'role_id')
    op.drop_column('users', 'last_login_at')
    op.drop_column('users', 'password_changed_at')
    
    # 9. Drop categories from articles
    op.drop_constraint('articles_category_id_fkey', 'articles', type_='foreignkey')
    op.drop_index('ix_articles_category_id', table_name='articles')
    op.drop_column('articles', 'category_id')
    
    # 10. Drop composite index from consent_logs
    op.drop_index('ix_consent_logs_user_type_created', table_name='consent_logs')
    
    # 11. Drop enums
    op.execute("DROP TYPE IF EXISTS sentiment_label")
    op.execute("DROP TYPE IF EXISTS user_article_type")
    op.execute("DROP TYPE IF EXISTS user_article_status")
    op.execute("DROP TYPE IF EXISTS complaint_status")
    
    # 12. Drop checks from articles
    op.drop_constraint('articles_sentiment_score_check', 'articles', type_='check')
    op.drop_constraint('articles_sentiment_confidence_check', 'articles', type_='check')

"""merge heads 577eaa90822f and 20241202_new_schema

Revision ID: m3r6e7h8d9s0
Revises: 577eaa90822f, 20241202_new_schema
Create Date: 2026-12-06 00:00:00.000000

Structural merge only: it unifies the two branches that both had
``31ccd0a28eb9`` as their down_revision so that ``alembic heads`` reports a
single head. It intentionally performs no schema changes.

NOTE: the historical chain still contains a legacy conflict (the
``sentiment_label`` enum is created with different value casing in
``044166bc81c4`` and ``20241202_new_schema``, and ``20241202_new_schema``
references legacy ``market_indicators`` tables). A full consolidation of the
migration history into a single baseline that matches the current SQLAlchemy
models requires a separate, explicitly planned migration and must not be done
as a destructive edit of applied history. Runtime schema creation uses
``Base.metadata.create_all`` (see ``app/database.py``), so this does not affect
application start-up.
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'm3r6e7h8d9s0'
down_revision = ('577eaa90822f', '20241202_new_schema')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
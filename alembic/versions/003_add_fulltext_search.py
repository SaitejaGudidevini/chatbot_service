"""Add full-text search tsvector column and GIN index to qa_pairs.

Revision ID: 003
Revises: 002
"""

from typing import Union

from alembic import op
import sqlalchemy as sa

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add generated tsvector column combining question + answer
    op.execute("""
        ALTER TABLE qa_pairs
        ADD COLUMN search_tsv tsvector
        GENERATED ALWAYS AS (
            setweight(to_tsvector('english', coalesce(question, '')), 'A') ||
            setweight(to_tsvector('english', coalesce(answer, '')), 'B')
        ) STORED;
    """)

    # GIN index for fast full-text search
    op.execute("""
        CREATE INDEX ix_qa_pairs_search_tsv ON qa_pairs USING GIN (search_tsv);
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_qa_pairs_search_tsv;")
    op.execute("ALTER TABLE qa_pairs DROP COLUMN IF EXISTS search_tsv;")

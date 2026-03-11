"""GOV-3 through GOV-8: governance features

Revision ID: 002
Revises: 001
Create Date: 2026-03-10
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # GOV-4: Topic lifecycle status (draft/published/archived)
    op.add_column("topics", sa.Column("status", sa.String(20), server_default="published", nullable=False))

    # GOV-7: Freshness tracking
    op.add_column("topics", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))

    # GOV-8: QA pair review status (approved/pending/rejected)
    op.add_column("qa_pairs", sa.Column("review_status", sa.String(20), server_default="approved", nullable=False))

    # GOV-5: Audit log
    op.create_table(
        "audit_log",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("client_id", sa.UUID(), sa.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_audit_log_client_time", "audit_log", ["client_id", "created_at"])

    # GOV-6: Chat feedback (thumbs up/down)
    op.create_table(
        "chat_feedback",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("conversation_id", sa.UUID(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", sa.UUID(), sa.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_feedback_client", "chat_feedback", ["client_id", "created_at"])
    op.create_index("ix_chat_feedback_conversation", "chat_feedback", ["conversation_id"], unique=True)


def downgrade() -> None:
    op.drop_table("chat_feedback")
    op.drop_table("audit_log")
    op.drop_column("qa_pairs", "review_status")
    op.drop_column("topics", "reviewed_at")
    op.drop_column("topics", "status")

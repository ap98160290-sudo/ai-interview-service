"""add question tag

Revision ID: 20260813_add_question_tag
Revises: 20260813_add_interview_position
Create Date: 2026-08-13
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20260813_add_question_tag"
down_revision = "20260813_add_interview_position"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "question",
        sa.Column("tag", sa.String(length=100), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("question", "tag")

"""add interview position

Revision ID: 20260813_add_interview_position
Revises: 4e00f2432d95
Create Date: 2026-08-13
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20260813_add_interview_position"
down_revision = "4e00f2432d95"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "interview",
        sa.Column("position", sa.String(length=100), nullable=False, server_default="")
    )


def downgrade() -> None:
    op.drop_column("interview", "position")

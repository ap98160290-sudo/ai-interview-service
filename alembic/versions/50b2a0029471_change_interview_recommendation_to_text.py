"""change interview recommendation to text

Revision ID: 50b2a0029471
Revises: 52107c6c24bb
Create Date: 2026-08-21 16:47:43.285864

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "50b2a0029471"

down_revision: Union[str, Sequence[str], None] = "52107c6c24bb"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.alter_column(
        "interview_analysis",
        "recommendation",
        existing_type=sa.VARCHAR(length=160),
        type_=sa.Text(),
        existing_nullable=True,
    )


def downgrade() -> None:

    op.alter_column(
        "interview_analysis",
        "recommendation",
        existing_type=sa.Text(),
        type_=sa.VARCHAR(length=160),
        existing_nullable=True,
    )
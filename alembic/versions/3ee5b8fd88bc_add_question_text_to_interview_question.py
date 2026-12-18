"""add question text to interview question

Revision ID: 3ee5b8fd88bc
Revises: 2bf80bdec3af
Create Date: 2026-08-20 16:43:23.492356

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3ee5b8fd88bc'

down_revision: Union[str, Sequence[str], None] = '2bf80bdec3af'

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        'interview_question',
        sa.Column(
            'question_text',
            sa.Text(),
            nullable=True
        )
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column(
        'interview_question',
        'question_text'
    )
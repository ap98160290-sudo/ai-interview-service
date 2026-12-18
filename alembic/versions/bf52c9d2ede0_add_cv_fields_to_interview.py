"""add cv fields to interview

Revision ID: bf52c9d2ede0
Revises: 3ee5b8fd88bc
Create Date: 2026-08-20 18:35:14.901648

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bf52c9d2ede0'

down_revision: Union[str, Sequence[str], None] = '3ee5b8fd88bc'

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        'interview',
        sa.Column(
            'cv_pdf_path',
            sa.String(length=500),
            nullable=True
        )
    )

    op.add_column(
        'interview',
        sa.Column(
            'cv_extracted_text',
            sa.Text(),
            nullable=True
        )
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column(
        'interview',
        'cv_extracted_text'
    )

    op.drop_column(
        'interview',
        'cv_pdf_path'
    )
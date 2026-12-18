"""remove legacy question table

Revision ID: 8c148b5ce8a6
Revises: 50b2a0029471
Create Date: 2026-08-21 17:17:48.028956

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8c148b5ce8a6"

down_revision: Union[str, Sequence[str], None] = "50b2a0029471"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # The Question table is no longer used.
    #
    # Dynamic questions are now stored directly in
    # interview_question.question_text.
    #
    # The old FK from interview_question.question_id
    # has already been removed in migration 52107c6c24bb.

    op.drop_table("question")


def downgrade() -> None:

    # Recreate the legacy Question table.
    #
    # WARNING:
    # Data that existed in the Question table before the upgrade
    # cannot be restored automatically.

    op.create_table(
        "question",

        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "text",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "difficulty",
            sa.String(length=50),
            nullable=True,
        ),

        sa.Column(
            "topic",
            sa.String(length=100),
            nullable=True,
        ),

        sa.Column(
            "tag",
            sa.String(length=100),
            nullable=True,
        ),

        sa.PrimaryKeyConstraint(
            "id",
            name="question_pkey",
        ),
    )

    op.create_index(
        "ix_question_id",
        "question",
        ["id"],
        unique=False,
    )

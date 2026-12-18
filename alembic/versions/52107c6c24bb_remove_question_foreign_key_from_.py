"""remove question foreign key from interview question

Revision ID: 52107c6c24bb
Revises: bf52c9d2ede0
Create Date: 2026-08-21 15:50:48.826189

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "52107c6c24bb"

down_revision: Union[str, Sequence[str], None] = "bf52c9d2ede0"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # Remove the foreign key from interview_question.question_id
    op.drop_constraint(
        "interview_question_question_id_fkey",
        "interview_question",
        type_="foreignkey",
    )

    # Remove the old question_id column
    op.drop_column(
        "interview_question",
        "question_id",
    )


def downgrade() -> None:

    # Restore question_id column.
    #
    # It is nullable during downgrade because existing
    # InterviewQuestion rows may no longer have a corresponding
    # Question record in the new architecture.
    op.add_column(
        "interview_question",
        sa.Column(
            "question_id",
            sa.Integer(),
            nullable=True,
        ),
    )

    # Restore the old foreign key.
    op.create_foreign_key(
        "interview_question_question_id_fkey",
        "interview_question",
        "question",
        ["question_id"],
        ["id"],
    )
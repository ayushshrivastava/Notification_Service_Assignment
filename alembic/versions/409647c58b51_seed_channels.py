"""seed channels

Revision ID: 409647c58b51
Revises: 90eef536a3a6
Create Date: 2026-03-31 11:52:22.401338

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from uuid import uuid4


# revision identifiers, used by Alembic.
revision: str = "409647c58b51"
down_revision: Union[str, Sequence[str], None] = "90eef536a3a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    channels_table = sa.table(
        "channels",
        sa.column("id", sa.UUID),
        sa.column("name", sa.String),
        sa.column("is_active", sa.Boolean),
    )

    op.bulk_insert(
        channels_table,
        [
            {
                "id": "893a7117-adef-401b-9ed2-2022fe7f48ec",
                "name": "email",
                "is_active": True,
            },
            {
                "id": "020f21f3-06f4-411e-8d58-d0f86bed1c73",
                "name": "sms",
                "is_active": True,
            },
            {
                "id": "a6a23bdd-47c0-462e-86b0-d4449f2de792",
                "name": "push",
                "is_active": True,
            },
        ],
    )


def downgrade():
    op.execute(
        """
    DELETE FROM channels
    WHERE name IN ('email', 'sms', 'push');
    """
    )

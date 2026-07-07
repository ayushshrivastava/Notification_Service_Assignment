"""add templates

Revision ID: 19236e1add04
Revises: 409647c58b51
Create Date: 2026-03-31 16:42:38.558781

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "19236e1add04"
down_revision: Union[str, Sequence[str], None] = "409647c58b51"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.create_table(
        "templates",
        sa.Column("id", sa.UUID, primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("channel_id", sa.UUID, sa.ForeignKey("channels.id"), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP, server_default=sa.func.now()),
    )

    # Seed templates
    op.execute(
        """
    INSERT INTO templates (id, name, channel_id, content)
    VALUES
    (
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        'order_update_email',
        '893a7117-adef-401b-9ed2-2022fe7f48ec',
        'Hello {{name}}, your order {{order_id}} has shipped.'
    ),
    (
        'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
        'otp_sms',
        '020f21f3-06f4-411e-8d58-d0f86bed1c73',
        'Your OTP is {{otp}}'
    )
    ON CONFLICT DO NOTHING;
    """
    )


def downgrade():
    op.drop_table("templates")

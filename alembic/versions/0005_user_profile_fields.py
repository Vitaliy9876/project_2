"""Профиль пользователя: имя и фото.

Revision ID: 0005_user_profile_fields
Revises: 0004_feed_likes_and_comments
Create Date: 2026-12-23 21:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005_user_profile_fields"
down_revision: str | Sequence[str] | None = "0004_feed_likes_and_comments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("display_name", sa.String(length=80), nullable=True),
        schema="auth",
    )
    op.add_column(
        "users",
        sa.Column("avatar_url", sa.String(length=255), nullable=True),
        schema="auth",
    )


def downgrade() -> None:
    op.drop_column("users", "avatar_url", schema="auth")
    op.drop_column("users", "display_name", schema="auth")

"""Схемы friends (заявки и дружба) и feed (записи ленты).

Revision ID: 0002_friendships_and_posts
Revises: 0001_initial_auth_schema
Create Date: 2026-12-23 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_friendships_and_posts"
down_revision: str | Sequence[str] | None = "0001_initial_auth_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS friends")
    op.execute("CREATE SCHEMA IF NOT EXISTS feed")

    op.create_table(
        "friendships",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_low_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_high_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("requester_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("user_low_id < user_high_id", name="ck_friends_friendships_order"),
        sa.CheckConstraint(
            "requester_id IN (user_low_id, user_high_id)",
            name="ck_friends_friendships_requester",
        ),
        sa.CheckConstraint("status IN ('pending', 'accepted')", name="ck_friends_friendships_status"),
        sa.ForeignKeyConstraint(
            ["requester_id"],
            ["auth.users.id"],
            name="fk_friends_friendships_requester_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_high_id"],
            ["auth.users.id"],
            name="fk_friends_friendships_user_high_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_low_id"],
            ["auth.users.id"],
            name="fk_friends_friendships_user_low_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_low_id",
            "user_high_id",
            name="uq_friends_friendships_pair",
        ),
        schema="friends",
    )
    op.create_index(
        "ix_friends_friendships_user_low_id",
        "friendships",
        ["user_low_id"],
        schema="friends",
    )
    op.create_index(
        "ix_friends_friendships_user_high_id",
        "friendships",
        ["user_high_id"],
        schema="friends",
    )

    op.create_table(
        "posts",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("author_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(text) >= 1 AND length(text) <= 1000",
            name="ck_feed_posts_text_length",
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["auth.users.id"],
            name="fk_feed_posts_author_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="feed",
    )
    op.create_index(
        "ix_feed_posts_author_id_created_at",
        "posts",
        ["author_id", "created_at"],
        schema="feed",
    )
    op.create_index(
        "ix_feed_posts_created_at",
        "posts",
        ["created_at"],
        schema="feed",
    )


def downgrade() -> None:
    op.drop_index("ix_feed_posts_created_at", table_name="posts", schema="feed")
    op.drop_index("ix_feed_posts_author_id_created_at", table_name="posts", schema="feed")
    op.drop_table("posts", schema="feed")
    op.execute("DROP SCHEMA IF EXISTS feed")

    op.drop_index("ix_friends_friendships_user_high_id", table_name="friendships", schema="friends")
    op.drop_index("ix_friends_friendships_user_low_id", table_name="friendships", schema="friends")
    op.drop_table("friendships", schema="friends")
    op.execute("DROP SCHEMA IF EXISTS friends")

"""Схема feed: лайки и комментарии к записям.

Revision ID: 0004_feed_likes_and_comments
Revises: 0003_chats_and_messages
Create Date: 2026-12-23 20:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004_feed_likes_and_comments"
down_revision: str | Sequence[str] | None = "0003_chats_and_messages"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "post_likes",
        sa.Column("post_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["feed.posts.id"],
            name="fk_feed_post_likes_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth.users.id"],
            name="fk_feed_post_likes_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("post_id", "user_id"),
        schema="feed",
    )
    op.create_index(
        "ix_feed_post_likes_user_id",
        "post_likes",
        ["user_id"],
        schema="feed",
    )

    op.create_table(
        "post_comments",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("post_id", sa.Uuid(as_uuid=True), nullable=False),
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
            name="ck_feed_post_comments_text_length",
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["feed.posts.id"],
            name="fk_feed_post_comments_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["auth.users.id"],
            name="fk_feed_post_comments_author_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="feed",
    )
    op.create_index(
        "ix_feed_post_comments_post_id_created_at",
        "post_comments",
        ["post_id", "created_at"],
        schema="feed",
    )
    op.create_index(
        "ix_feed_post_comments_author_id",
        "post_comments",
        ["author_id"],
        schema="feed",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_feed_post_comments_author_id",
        table_name="post_comments",
        schema="feed",
    )
    op.drop_index(
        "ix_feed_post_comments_post_id_created_at",
        table_name="post_comments",
        schema="feed",
    )
    op.drop_table("post_comments", schema="feed")

    op.drop_index(
        "ix_feed_post_likes_user_id",
        table_name="post_likes",
        schema="feed",
    )
    op.drop_table("post_likes", schema="feed")

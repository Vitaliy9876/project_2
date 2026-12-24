"""Схема chats: чаты, участники и сообщения.

Revision ID: 0003_chats_and_messages
Revises: 0002_friendships_and_posts
Create Date: 2026-12-23 19:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_chats_and_messages"
down_revision: str | Sequence[str] | None = "0002_friendships_and_posts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS chats")

    op.create_table(
        "chats",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=True),
        sa.Column("owner_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("direct_user_low_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("direct_user_high_id", sa.Uuid(as_uuid=True), nullable=True),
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
        sa.CheckConstraint("kind IN ('direct', 'group')", name="ck_chats_chats_kind"),
        sa.CheckConstraint(
            "(kind = 'direct' AND title IS NULL AND owner_id IS NULL "
            "AND direct_user_low_id IS NOT NULL AND direct_user_high_id IS NOT NULL "
            "AND direct_user_low_id < direct_user_high_id) "
            "OR (kind = 'group' AND title IS NOT NULL AND owner_id IS NOT NULL "
            "AND direct_user_low_id IS NULL AND direct_user_high_id IS NULL)",
            name="ck_chats_chats_shape",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["auth.users.id"],
            name="fk_chats_chats_owner_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["direct_user_low_id"],
            ["auth.users.id"],
            name="fk_chats_chats_direct_user_low_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["direct_user_high_id"],
            ["auth.users.id"],
            name="fk_chats_chats_direct_user_high_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "direct_user_low_id",
            "direct_user_high_id",
            name="uq_chats_chats_direct_pair",
        ),
        schema="chats",
    )
    op.create_index(
        "ix_chats_chats_updated_at",
        "chats",
        ["updated_at"],
        schema="chats",
    )

    op.create_table(
        "chat_members",
        sa.Column("chat_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["chat_id"],
            ["chats.chats.id"],
            name="fk_chats_chat_members_chat_id_chats",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth.users.id"],
            name="fk_chats_chat_members_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("chat_id", "user_id"),
        schema="chats",
    )
    op.create_index(
        "ix_chats_chat_members_user_id",
        "chat_members",
        ["user_id"],
        schema="chats",
    )

    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("chat_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("sender_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(text) >= 1 AND length(text) <= 2000",
            name="ck_chats_messages_text_length",
        ),
        sa.ForeignKeyConstraint(
            ["chat_id"],
            ["chats.chats.id"],
            name="fk_chats_messages_chat_id_chats",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sender_id"],
            ["auth.users.id"],
            name="fk_chats_messages_sender_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="chats",
    )
    op.create_index(
        "ix_chats_messages_chat_id_created_at",
        "messages",
        ["chat_id", "created_at"],
        schema="chats",
    )
    op.create_index(
        "ix_chats_messages_sender_id",
        "messages",
        ["sender_id"],
        schema="chats",
    )


def downgrade() -> None:
    op.drop_index("ix_chats_messages_sender_id", table_name="messages", schema="chats")
    op.drop_index(
        "ix_chats_messages_chat_id_created_at",
        table_name="messages",
        schema="chats",
    )
    op.drop_table("messages", schema="chats")

    op.drop_index(
        "ix_chats_chat_members_user_id",
        table_name="chat_members",
        schema="chats",
    )
    op.drop_table("chat_members", schema="chats")

    op.drop_index("ix_chats_chats_updated_at", table_name="chats", schema="chats")
    op.drop_table("chats", schema="chats")
    op.execute("DROP SCHEMA IF EXISTS chats")

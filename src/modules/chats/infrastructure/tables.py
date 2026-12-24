from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)

from core.database import metadata

DATABASE_SCHEMA = "chats"

CHATS_TABLE = Table(
    "chats",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column("kind", String(16), nullable=False),
    Column("title", String(100), nullable=True),
    Column(
        "owner_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_chats_chats_owner_id_users",
            ondelete="CASCADE",
        ),
        nullable=True,
    ),
    Column(
        "direct_user_low_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_chats_chats_direct_user_low_id_users",
            ondelete="CASCADE",
        ),
        nullable=True,
    ),
    Column(
        "direct_user_high_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_chats_chats_direct_user_high_id_users",
            ondelete="CASCADE",
        ),
        nullable=True,
    ),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint("kind IN ('direct', 'group')", name="ck_chats_chats_kind"),
    CheckConstraint(
        "(kind = 'direct' AND title IS NULL AND owner_id IS NULL "
        "AND direct_user_low_id IS NOT NULL AND direct_user_high_id IS NOT NULL "
        "AND direct_user_low_id < direct_user_high_id) "
        "OR (kind = 'group' AND title IS NOT NULL AND owner_id IS NOT NULL "
        "AND direct_user_low_id IS NULL AND direct_user_high_id IS NULL)",
        name="ck_chats_chats_shape",
    ),
    UniqueConstraint(
        "direct_user_low_id",
        "direct_user_high_id",
        name="uq_chats_chats_direct_pair",
    ),
    Index("ix_chats_chats_updated_at", "updated_at"),
    schema=DATABASE_SCHEMA,
)

CHAT_MEMBERS_TABLE = Table(
    "chat_members",
    metadata,
    Column(
        "chat_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "chats.chats.id",
            name="fk_chats_chat_members_chat_id_chats",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_chats_chat_members_user_id_users",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
    Column(
        "joined_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Index("ix_chats_chat_members_user_id", "user_id"),
    schema=DATABASE_SCHEMA,
)

MESSAGES_TABLE = Table(
    "messages",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "chat_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "chats.chats.id",
            name="fk_chats_messages_chat_id_chats",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column(
        "sender_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_chats_messages_sender_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("text", Text, nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "length(text) >= 1 AND length(text) <= 2000",
        name="ck_chats_messages_text_length",
    ),
    Index("ix_chats_messages_chat_id_created_at", "chat_id", "created_at"),
    Index("ix_chats_messages_sender_id", "sender_id"),
    schema=DATABASE_SCHEMA,
)

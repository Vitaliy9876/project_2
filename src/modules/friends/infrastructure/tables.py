from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    func,
)

from core.database import metadata

DATABASE_SCHEMA = "friends"

FRIENDSHIPS_TABLE = Table(
    "friendships",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "user_low_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_friends_friendships_user_low_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column(
        "user_high_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_friends_friendships_user_high_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column(
        "requester_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_friends_friendships_requester_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("status", String(20), nullable=False),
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
    CheckConstraint("user_low_id < user_high_id", name="ck_friends_friendships_order"),
    CheckConstraint(
        "requester_id IN (user_low_id, user_high_id)",
        name="ck_friends_friendships_requester",
    ),
    CheckConstraint(
        "status IN ('pending', 'accepted')",
        name="ck_friends_friendships_status",
    ),
    UniqueConstraint(
        "user_low_id",
        "user_high_id",
        name="uq_friends_friendships_pair",
    ),
    Index("ix_friends_friendships_user_low_id", "user_low_id"),
    Index("ix_friends_friendships_user_high_id", "user_high_id"),
    schema=DATABASE_SCHEMA,
)

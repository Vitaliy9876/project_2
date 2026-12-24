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

DATABASE_SCHEMA = "auth"

USERS_TABLE = Table(
    "users",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column("status", String(20), nullable=False),
    Column("display_name", String(80), nullable=True),
    Column("avatar_url", String(255), nullable=True),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint("status IN ('active', 'blocked')", name="ck_auth_users_status"),
    schema=DATABASE_SCHEMA,
)

IDENTITY_TABLE = Table(
    "identity",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_auth_identity_user_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("type", String(20), nullable=False),
    Column("identifier", String(255), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "type IN ('email', 'phone', 'username')",
        name="ck_auth_identity_type",
    ),
    UniqueConstraint(
        "type",
        "identifier",
        name="uq_auth_identity_type_identifier",
    ),
    Index("ix_auth_identity_user_id", "user_id"),
    schema=DATABASE_SCHEMA,
)

CREDENTIAL_TABLE = Table(
    "credential",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_auth_credential_user_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("type", String(30), nullable=False),
    Column("secret", String(255), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    UniqueConstraint(
        "user_id",
        "type",
        name="uq_auth_credential_user_id_type",
    ),
    Index("ix_auth_credential_user_id", "user_id"),
    schema=DATABASE_SCHEMA,
)

SESSIONS_TABLE = Table(
    "sessions",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_auth_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("token_hash", String(64), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    UniqueConstraint("token_hash", name="uq_auth_sessions_token_hash"),
    Index("ix_auth_sessions_user_id", "user_id"),
    Index("ix_auth_sessions_expires_at", "expires_at"),
    schema=DATABASE_SCHEMA,
)

"""Начальная схема auth: пользователи, идентификаторы, доступы и сессии.

Revision ID: 0001_initial_auth_schema
Revises:
Create Date: 2026-12-23 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial_auth_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS auth")

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("status IN ('active', 'blocked')", name="ck_auth_users_status"),
        sa.PrimaryKeyConstraint("id"),
        schema="auth",
    )

    op.create_table(
        "identity",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=20), nullable=False),
        sa.Column("identifier", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "type IN ('email', 'phone', 'username')",
            name="ck_auth_identity_type",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth.users.id"],
            name="fk_auth_identity_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "type",
            "identifier",
            name="uq_auth_identity_type_identifier",
        ),
        schema="auth",
    )
    op.create_index("ix_auth_identity_user_id", "identity", ["user_id"], schema="auth")

    op.create_table(
        "credential",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=30), nullable=False),
        sa.Column("secret", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth.users.id"],
            name="fk_auth_credential_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "type",
            name="uq_auth_credential_user_id_type",
        ),
        schema="auth",
    )
    op.create_index("ix_auth_credential_user_id", "credential", ["user_id"], schema="auth")

    op.create_table(
        "sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth.users.id"],
            name="fk_auth_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_auth_sessions_token_hash"),
        schema="auth",
    )
    op.create_index("ix_auth_sessions_user_id", "sessions", ["user_id"], schema="auth")
    op.create_index("ix_auth_sessions_expires_at", "sessions", ["expires_at"], schema="auth")


def downgrade() -> None:
    op.drop_index("ix_auth_sessions_expires_at", table_name="sessions", schema="auth")
    op.drop_index("ix_auth_sessions_user_id", table_name="sessions", schema="auth")
    op.drop_table("sessions", schema="auth")

    op.drop_index("ix_auth_credential_user_id", table_name="credential", schema="auth")
    op.drop_table("credential", schema="auth")

    op.drop_index("ix_auth_identity_user_id", table_name="identity", schema="auth")
    op.drop_table("identity", schema="auth")

    op.drop_table("users", schema="auth")

    op.execute("DROP SCHEMA IF EXISTS auth")

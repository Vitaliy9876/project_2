from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from core.config import get_settings
from core.database import metadata

# Явный импорт таблиц регистрирует их в metadata для autogenerate.
from modules.auth.infrastructure import tables as _auth_tables  # noqa: F401
from modules.chats.infrastructure import tables as _chats_tables  # noqa: F401
from modules.feed.infrastructure import tables as _feed_tables  # noqa: F401
from modules.friends.infrastructure import tables as _friends_tables  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = metadata


def _database_url() -> str:
    """Единый источник DSN — настройки backend (VK20_DATABASE_URL / .env)."""
    return get_settings().database_url


def run_migrations_offline() -> None:
    """Генерирует SQL без подключения к базе (``alembic upgrade head --sql``)."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Применяет миграции через синхронное подключение psycopg."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = _database_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

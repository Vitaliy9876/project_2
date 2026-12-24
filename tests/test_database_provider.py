from pathlib import Path

import pytest
from dishka import make_async_container
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from core.config import Settings
from core.database.provider import DatabaseProvider
from core.di import AppProvider


def _container(db_path: Path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}",
    )
    return make_async_container(
        AppProvider(),
        DatabaseProvider(),
        context={Settings: settings},
    )


@pytest.mark.anyio
async def test_database_provider_rolls_back_uncommitted_changes_on_error(tmp_path: Path) -> None:
    container = _container(tmp_path / "rollback.db")
    try:
        async with container() as request_scope:
            connection = await request_scope.get(AsyncConnection)
            await connection.execute(text("CREATE TABLE rollback_probe (value INTEGER)"))
            await connection.commit()

        with pytest.raises(RuntimeError):
            async with container() as request_scope:
                connection = await request_scope.get(AsyncConnection)
                await connection.execute(text("INSERT INTO rollback_probe (value) VALUES (1)"))
                raise RuntimeError("interactor failed before commit")

        async with container() as request_scope:
            connection = await request_scope.get(AsyncConnection)
            result = await connection.execute(text("SELECT COUNT(*) FROM rollback_probe"))
            assert result.scalar_one() == 0
    finally:
        await container.close()


@pytest.mark.anyio
async def test_database_provider_rolls_back_on_integrity_error(tmp_path: Path) -> None:
    container = _container(tmp_path / "conflict.db")
    try:
        async with container() as request_scope:
            connection = await request_scope.get(AsyncConnection)
            await connection.execute(
                text("CREATE TABLE conflict_probe (value INTEGER PRIMARY KEY)")
            )
            await connection.execute(text("INSERT INTO conflict_probe (value) VALUES (1)"))
            await connection.commit()

        with pytest.raises(IntegrityError):
            async with container() as request_scope:
                connection = await request_scope.get(AsyncConnection)
                await connection.execute(text("INSERT INTO conflict_probe (value) VALUES (1)"))
                await connection.commit()

        async with container() as request_scope:
            connection = await request_scope.get(AsyncConnection)
            result = await connection.execute(text("SELECT COUNT(*) FROM conflict_probe"))
            assert result.scalar_one() == 1
    finally:
        await container.close()

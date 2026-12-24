from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncEngine

# Общее хранилище описаний таблиц. Модули добавляют сюда свои Table,
# а Alembic использует его как target_metadata для autogenerate.
metadata = MetaData()


async def init_sqlite_database(engine: AsyncEngine) -> None:
    """Создаёт таблицы в SQLite для локального демо-запуска без PostgreSQL.

    Рабочий режим — PostgreSQL, где схема создаётся и обновляется только
    миграциями Alembic. SQLite используется как временный локальный режим,
    чтобы посмотреть проект без Docker.
    """
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)

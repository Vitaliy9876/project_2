from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from core.database.transaction_manager import (
    SQLAlchemyTransactionManager,
    TransactionManager,
)


class DatabaseProvider(Provider):
    """Открывает соединение на запрос и откатывает транзакцию при ошибке.

    Коммит выполняют интеракторы через TransactionManager. Если сценарий
    завершился исключением, провайдер сам откатывает незакоммиченную транзакцию.
    """

    @provide(scope=Scope.REQUEST)
    async def get_connection(self, engine: AsyncEngine) -> AsyncGenerator[AsyncConnection]:
        async with engine.connect() as connection:
            try:
                yield connection
            except IntegrityError as exc:
                await connection.rollback()
                raise exc
            except Exception:
                await connection.rollback()
                raise

    @provide(scope=Scope.REQUEST)
    def get_transaction_manager(self, connection: AsyncConnection) -> TransactionManager:
        return SQLAlchemyTransactionManager(connection)

import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from core.database.transaction_manager.base import TransactionManager

logger = logging.getLogger(__name__)


class SQLAlchemyTransactionManager(TransactionManager):
    """Transaction manager поверх SQLAlchemy Core AsyncConnection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def commit(self) -> None:
        try:
            await self._connection.commit()
        except IntegrityError as exc:
            await self._connection.rollback()
            logger.warning("Конфликт при сохранении: %s", exc)
            raise

    async def rollback(self) -> None:
        await self._connection.rollback()

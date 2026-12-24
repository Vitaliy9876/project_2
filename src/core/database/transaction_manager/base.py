from abc import ABC, abstractmethod


class TransactionManager(ABC):
    """Управляет завершением транзакции в рамках запроса."""

    @abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError

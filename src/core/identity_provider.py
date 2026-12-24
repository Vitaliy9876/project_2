from abc import ABC, abstractmethod
from uuid import UUID


class SessionTokenGetter(ABC):
    """Интерфейс получения токена сессии из входящего запроса.

    Конкретный способ передачи токена (HTTP-заголовок, cookie и т.п.)
    определяется реализацией в модуле-владельце.
    """

    @abstractmethod
    async def get(self) -> str | None:
        raise NotImplementedError()


class IdentityProvider(ABC):
    """Общий для всех модулей интерфейс получения текущего пользователя."""

    @abstractmethod
    async def get_current_user_id(self) -> UUID:
        raise NotImplementedError()

    @abstractmethod
    async def get_current_session_id(self) -> UUID:
        raise NotImplementedError()

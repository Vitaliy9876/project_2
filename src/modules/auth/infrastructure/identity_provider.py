from datetime import UTC, datetime
from uuid import UUID

from core.identity_provider import IdentityProvider, SessionTokenGetter
from modules.auth.domain.entities import Session
from modules.auth.domain.exceptions import SessionExpiredError, UnauthorizedError
from modules.auth.infrastructure.repositories import SessionRepository, UserRepository
from modules.auth.infrastructure.security import hash_session_token


class HTTPIdentityProvider(IdentityProvider):
    """Identity Provider на основе bearer-токена сессии из HTTP-запроса.

    Интерфейс лежит в core, реализация — в модуле auth. Результат проверки
    кешируется на время жизни запроса.
    """

    def __init__(
        self,
        session_token_getter: SessionTokenGetter,
        session_repository: SessionRepository,
        user_repository: UserRepository,
    ) -> None:
        self._session_token_getter = session_token_getter
        self._session_repository = session_repository
        self._user_repository = user_repository
        self._active_session: Session | None = None

    async def _get_active_session(self) -> Session:
        if self._active_session is not None:
            return self._active_session

        token = await self._session_token_getter.get()
        if token is None:
            raise UnauthorizedError("Требуется авторизация")

        session = await self._session_repository.get_by_token_hash(hash_session_token(token))
        if session is None:
            raise UnauthorizedError("Сессия не найдена. Войдите снова")

        now = datetime.now(UTC)
        if now > session.expires_at:
            raise SessionExpiredError("Сессия истекла. Войдите снова")

        user = await self._user_repository.get_by_id(session.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("Требуется авторизация")

        self._active_session = session
        return session

    async def get_current_user_id(self) -> UUID:
        session = await self._get_active_session()
        return session.user_id

    async def get_current_session_id(self) -> UUID:
        session = await self._get_active_session()
        return session.id

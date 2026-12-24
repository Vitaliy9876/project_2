from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from modules.auth.domain.exceptions import SessionExpiredError, UnauthorizedError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        SessionRepository,
        UserRepository,
    )
    from modules.auth.infrastructure.security import SessionTokenService


@dataclass(frozen=True, slots=True)
class AuthenticateSessionDTO:
    session_token: str


@dataclass(frozen=True, slots=True)
class AuthenticateSessionResultDTO:
    user_id: UUID
    status: str
    created_at: datetime
    session_id: UUID


class AuthenticateSessionInteractor:
    """Проверяет токен сессии и возвращает аутентифицированного пользователя."""

    def __init__(
        self,
        sessions: SessionRepository,
        users: UserRepository,
        tokens: SessionTokenService,
        transaction_manager: TransactionManager,
    ) -> None:
        self._sessions = sessions
        self._users = users
        self._tokens = tokens
        self._transaction_manager = transaction_manager

    async def execute(self, dto: AuthenticateSessionDTO) -> AuthenticateSessionResultDTO:
        if not dto.session_token:
            raise UnauthorizedError("Требуется авторизация")

        session = await self._sessions.get_by_token_hash(self._tokens.hash(dto.session_token))
        if session is None:
            raise UnauthorizedError("Сессия не найдена. Войдите снова")

        try:
            session.ensure_valid(datetime.now(UTC))
        except SessionExpiredError as exc:
            raise SessionExpiredError("Сессия истекла. Войдите снова") from exc

        user = await self._users.get_by_id(session.user_id)
        if user is None:
            raise UnauthorizedError("Пользователь не найден")
        user.ensure_can_authenticate()

        return AuthenticateSessionResultDTO(
            user_id=user.id,
            status=user.status.value,
            created_at=user.created_at,
            session_id=session.id,
        )

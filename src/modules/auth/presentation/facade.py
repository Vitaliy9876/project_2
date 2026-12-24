"""Публичный интерфейс модуля auth для других модулей.

Другие ограниченные контексты должны импортировать ТОЛЬКО из этого файла:
``AuthFacade``, ``AuthenticatedUser``, ``AuthUserDTO`` и ``AuthUserSummary``.
Общий интерфейс ``IdentityProvider`` живёт в ``core.identity_provider``.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from modules.auth.application.interactors.authenticate_session import (
    AuthenticateSessionDTO,
    AuthenticateSessionInteractor,
)
from modules.auth.application.interactors.get_user_by_id import (
    GetUserByIdDTO,
    GetUserByIdInteractor,
)
from modules.auth.application.interactors.get_user_summaries import (
    GetUserSummariesDTO,
    GetUserSummariesInteractor,
)
from modules.auth.application.interactors.search_users import (
    SearchUsersDTO,
    SearchUsersInteractor,
)

__all__ = [
    "AuthFacade",
    "AuthUserDTO",
    "AuthUserSummary",
    "AuthenticatedUser",
]


@dataclass(frozen=True, slots=True)
class AuthUserDTO:
    id: UUID
    status: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    """Публичное представление аутентифицированного пользователя для других модулей."""

    id: UUID
    status: str
    created_at: datetime
    session_id: UUID


@dataclass(frozen=True, slots=True)
class AuthUserSummary:
    """Краткая публичная карточка пользователя для списков и ленты."""

    id: UUID
    display_name: str
    identity_type: str
    status: str
    avatar_url: str | None = None


class AuthFacade:
    """Фасад auth-модуля.

    Другие модули не обращаются к репозиториям auth напрямую — только к этому
    фасаду или к ``IdentityProvider`` из ``core``.
    """

    def __init__(
        self,
        authenticate_session: AuthenticateSessionInteractor,
        get_user_by_id: GetUserByIdInteractor,
        search_users: SearchUsersInteractor,
        get_user_summaries: GetUserSummariesInteractor,
    ) -> None:
        self._authenticate_session = authenticate_session
        self._get_user_by_id = get_user_by_id
        self._search_users = search_users
        self._get_user_summaries = get_user_summaries

    async def authenticate(self, session_token: str) -> AuthenticatedUser:
        result = await self._authenticate_session.execute(
            AuthenticateSessionDTO(session_token=session_token)
        )
        return AuthenticatedUser(
            id=result.user_id,
            status=result.status,
            created_at=result.created_at,
            session_id=result.session_id,
        )

    async def get_user(self, user_id: UUID) -> AuthUserDTO | None:
        result = await self._get_user_by_id.execute(GetUserByIdDTO(user_id=user_id))
        if result is None:
            return None
        return AuthUserDTO(
            id=result.user_id,
            status=result.status,
            created_at=result.created_at,
        )

    async def search_users(self, query: str, limit: int = 20) -> list[AuthUserSummary]:
        results = await self._search_users.execute(SearchUsersDTO(query=query, limit=limit))
        return [
            AuthUserSummary(
                id=item.user_id,
                display_name=item.display_name,
                identity_type=item.identity_type,
                status="active",
                avatar_url=item.avatar_url,
            )
            for item in results
        ]

    async def get_user_summaries(self, user_ids: Sequence[UUID]) -> dict[UUID, AuthUserSummary]:
        results = await self._get_user_summaries.execute(
            GetUserSummariesDTO(user_ids=tuple(user_ids))
        )
        return {
            item.user_id: AuthUserSummary(
                id=item.user_id,
                display_name=item.display_name,
                identity_type=item.identity_type,
                status=item.status,
                avatar_url=item.avatar_url,
            )
            for item in results
        }

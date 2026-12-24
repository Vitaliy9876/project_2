from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.domain.exceptions import UserNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        IdentityRepository,
        UserRepository,
    )


@dataclass(frozen=True, slots=True)
class GetUserProfileDTO:
    user_id: UUID


@dataclass(frozen=True, slots=True)
class UserProfileDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    status: str
    created_at: datetime
    avatar_url: str | None


class GetUserProfileInteractor:
    """Публичная карточка пользователя для страницы профиля."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        identities: IdentityRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._users = users
        self._identities = identities
        self._transaction_manager = transaction_manager

    async def execute(self, dto: GetUserProfileDTO) -> UserProfileDTO:
        await self._identity_provider.get_current_user_id()

        user = await self._users.get_by_id(dto.user_id)
        if user is None:
            raise UserNotFoundError("Пользователь не найден")

        identities = await self._identities.list_by_user_ids((user.id,))
        primary_identity = identities[0] if identities else None
        display_name = user.display_name or (
            primary_identity.identifier if primary_identity else "Пользователь"
        )
        return UserProfileDTO(
            user_id=user.id,
            display_name=display_name,
            identity_type=(primary_identity.identity_type.value if primary_identity else "unknown"),
            status=user.status.value,
            created_at=user.created_at,
            avatar_url=user.avatar_url,
        )

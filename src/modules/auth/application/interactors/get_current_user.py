from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.domain.exceptions import UnauthorizedError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        IdentityRepository,
        UserRepository,
    )


@dataclass(frozen=True, slots=True)
class GetCurrentUserDTO:
    pass


@dataclass(frozen=True, slots=True)
class CurrentUserIdentityDTO:
    identity_type: str
    identifier: str


@dataclass(frozen=True, slots=True)
class CurrentUserDTO:
    user_id: UUID
    status: str
    created_at: datetime
    display_name: str | None
    avatar_url: str | None
    identities: tuple[CurrentUserIdentityDTO, ...]


class GetCurrentUserInteractor:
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

    async def execute(self, dto: GetCurrentUserDTO) -> CurrentUserDTO:
        user_id = await self._identity_provider.get_current_user_id()
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Пользователь не найден")
        user.ensure_can_authenticate()

        identities = await self._identities.list_by_user_id(user_id)

        return CurrentUserDTO(
            user_id=user.id,
            status=user.status.value,
            created_at=user.created_at,
            display_name=user.display_name,
            avatar_url=user.avatar_url,
            identities=tuple(
                CurrentUserIdentityDTO(
                    identity_type=identity.identity_type.value,
                    identifier=identity.identifier,
                )
                for identity in identities
            ),
        )

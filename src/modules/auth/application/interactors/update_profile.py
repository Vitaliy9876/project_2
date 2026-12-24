from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.domain.exceptions import UnauthorizedError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import UserRepository


@dataclass(frozen=True, slots=True)
class UpdateProfileDTO:
    display_name: str


@dataclass(frozen=True, slots=True)
class UpdatedProfileDTO:
    user_id: UUID
    display_name: str | None
    avatar_url: str | None


class UpdateProfileInteractor:
    """Меняет отображаемое имя текущего пользователя."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._users = users
        self._transaction_manager = transaction_manager

    async def execute(self, dto: UpdateProfileDTO) -> UpdatedProfileDTO:
        user_id = await self._identity_provider.get_current_user_id()
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Пользователь не найден")

        user.change_display_name(dto.display_name)
        await self._users.update(user)
        await self._transaction_manager.commit()

        return UpdatedProfileDTO(
            user_id=user.id,
            display_name=user.display_name,
            avatar_url=user.avatar_url,
        )

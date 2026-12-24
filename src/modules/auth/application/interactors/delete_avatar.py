from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.domain.exceptions import UnauthorizedError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.avatar_storage import AvatarStorage
    from modules.auth.infrastructure.repositories import UserRepository


@dataclass(frozen=True, slots=True)
class DeleteAvatarDTO:
    pass


@dataclass(frozen=True, slots=True)
class DeletedAvatarDTO:
    user_id: UUID


class DeleteAvatarInteractor:
    """Удаляет фото профиля текущего пользователя (аватар снова будет с инициалами)."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        avatar_storage: AvatarStorage,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._users = users
        self._avatar_storage = avatar_storage
        self._transaction_manager = transaction_manager

    async def execute(self, dto: DeleteAvatarDTO) -> DeletedAvatarDTO:
        user_id = await self._identity_provider.get_current_user_id()
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Пользователь не найден")

        old_url = user.avatar_url
        if old_url is not None:
            user.change_avatar(None)
            await self._users.update(user)
            await self._transaction_manager.commit()
            await self._avatar_storage.delete(old_url)

        return DeletedAvatarDTO(user_id=user.id)

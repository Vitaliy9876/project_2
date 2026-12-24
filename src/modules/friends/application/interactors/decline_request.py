from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.friends.domain.exceptions import FriendshipNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class DeclineFriendRequestDTO:
    request_id: UUID


class DeclineFriendRequestInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._friendships = friendships
        self._transaction_manager = transaction_manager

    async def execute(self, dto: DeclineFriendRequestDTO) -> None:
        actor_id = await self._identity_provider.get_current_user_id()
        friendship = await self._friendships.get_by_id(dto.request_id)
        if friendship is None:
            raise FriendshipNotFoundError("Заявка не найдена")

        friendship.ensure_can_be_declined_by(actor_id)
        await self._friendships.delete(friendship.id)
        await self._transaction_manager.commit()

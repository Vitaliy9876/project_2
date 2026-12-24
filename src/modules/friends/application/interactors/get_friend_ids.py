from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class GetFriendIdsDTO:
    user_id: UUID


@dataclass(frozen=True, slots=True)
class GetFriendIdsResultDTO:
    friend_ids: tuple[UUID, ...]


class GetFriendIdsInteractor:
    """Возвращает идентификаторы подтверждённых друзей пользователя."""

    def __init__(
        self,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._friendships = friendships
        self._transaction_manager = transaction_manager

    async def execute(self, dto: GetFriendIdsDTO) -> GetFriendIdsResultDTO:
        friendships = await self._friendships.list_accepted(dto.user_id)
        return GetFriendIdsResultDTO(
            friend_ids=tuple(friendship.other_user_id(dto.user_id) for friendship in friendships)
        )

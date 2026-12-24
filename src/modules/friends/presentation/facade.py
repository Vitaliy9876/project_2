from uuid import UUID

from modules.friends.application.interactors.get_friend_ids import (
    GetFriendIdsDTO,
    GetFriendIdsInteractor,
)

__all__ = ["FriendsFacade"]


class FriendsFacade:
    """Публичный интерфейс модуля friends для других модулей (например, ленты)."""

    def __init__(self, get_friend_ids: GetFriendIdsInteractor) -> None:
        self._get_friend_ids = get_friend_ids

    async def get_friend_ids(self, user_id: UUID) -> tuple[UUID, ...]:
        result = await self._get_friend_ids.execute(GetFriendIdsDTO(user_id=user_id))
        return result.friend_ids

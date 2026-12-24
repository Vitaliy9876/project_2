from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class ListFriendsDTO:
    pass


@dataclass(frozen=True, slots=True)
class FriendDTO:
    friendship_id: UUID
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    since: datetime


class ListFriendsInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._friendships = friendships
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: ListFriendsDTO) -> list[FriendDTO]:
        user_id = await self._identity_provider.get_current_user_id()
        friendships = await self._friendships.list_accepted(user_id)
        other_user_ids = tuple(friendship.other_user_id(user_id) for friendship in friendships)
        summaries = await self._auth_facade.get_user_summaries(other_user_ids)

        friends: list[FriendDTO] = []
        for friendship in friendships:
            other_id = friendship.other_user_id(user_id)
            summary = summaries.get(other_id)
            friends.append(
                FriendDTO(
                    friendship_id=friendship.id,
                    user_id=other_id,
                    display_name=summary.display_name if summary else "Пользователь",
                    identity_type=summary.identity_type if summary else "unknown",
                    avatar_url=summary.avatar_url if summary else None,
                    since=friendship.updated_at,
                )
            )
        return friends

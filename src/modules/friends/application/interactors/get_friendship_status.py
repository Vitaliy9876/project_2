from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.friends.domain.exceptions import UserNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class GetFriendshipStatusDTO:
    user_id: UUID


@dataclass(frozen=True, slots=True)
class FriendshipStatusDTO:
    user_id: UUID
    status: str
    friendship_id: UUID | None
    since: datetime | None


class GetFriendshipStatusInteractor:
    """Текущая связь между пользователем и другим человеком."""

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

    async def execute(self, dto: GetFriendshipStatusDTO) -> FriendshipStatusDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        target_id = dto.user_id
        if target_id == actor_id:
            return FriendshipStatusDTO(
                user_id=target_id,
                status="self",
                friendship_id=None,
                since=None,
            )

        summaries = await self._auth_facade.get_user_summaries((target_id,))
        if target_id not in summaries:
            raise UserNotFoundError("Пользователь не найден")

        friendship = await self._friendships.get_between(actor_id, target_id)
        if friendship is None:
            return FriendshipStatusDTO(
                user_id=target_id,
                status="none",
                friendship_id=None,
                since=None,
            )

        if friendship.is_accepted:
            status = "friends"
            since = friendship.updated_at
        elif friendship.requester_id == actor_id:
            status = "outgoing_pending"
            since = friendship.created_at
        else:
            status = "incoming_pending"
            since = friendship.created_at

        return FriendshipStatusDTO(
            user_id=target_id,
            status=status,
            friendship_id=friendship.id,
            since=since,
        )

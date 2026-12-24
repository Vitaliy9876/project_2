from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.friends.domain.exceptions import FriendshipNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class AcceptFriendRequestDTO:
    request_id: UUID


@dataclass(frozen=True, slots=True)
class AcceptedFriendDTO:
    friendship_id: UUID
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    since: datetime


class AcceptFriendRequestInteractor:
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

    async def execute(self, dto: AcceptFriendRequestDTO) -> AcceptedFriendDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        friendship = await self._friendships.get_by_id(dto.request_id)
        if friendship is None:
            raise FriendshipNotFoundError("Заявка не найдена")

        friendship.accept(actor_id)
        await self._friendships.update(friendship)

        requester = friendship.requester_id
        summaries = await self._auth_facade.get_user_summaries((requester,))
        summary = summaries.get(requester)

        await self._transaction_manager.commit()
        return AcceptedFriendDTO(
            friendship_id=friendship.id,
            user_id=requester,
            display_name=summary.display_name if summary else "Пользователь",
            identity_type=summary.identity_type if summary else "unknown",
            avatar_url=summary.avatar_url if summary else None,
            since=friendship.updated_at,
        )

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Literal
from uuid import UUID

from core.identity_provider import IdentityProvider

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.friends.domain.entities import Friendship
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class ListFriendRequestsDTO:
    direction: Literal["incoming", "outgoing"]


@dataclass(frozen=True, slots=True)
class FriendRequestDTO:
    request_id: UUID
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    created_at: datetime


class ListFriendRequestsInteractor:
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

    async def execute(self, dto: ListFriendRequestsDTO) -> list[FriendRequestDTO]:
        user_id = await self._identity_provider.get_current_user_id()
        if dto.direction == "incoming":
            requests = await self._friendships.list_pending_incoming(user_id)
        else:
            requests = await self._friendships.list_pending_outgoing(user_id)

        def counterpart_id(request: Friendship) -> UUID:
            if dto.direction == "incoming":
                return request.requester_id
            return request.addressee_id

        counterpart_ids = tuple(counterpart_id(request) for request in requests)
        summaries = await self._auth_facade.get_user_summaries(counterpart_ids)

        items: list[FriendRequestDTO] = []
        for request in requests:
            other_id = counterpart_id(request)
            summary = summaries.get(other_id)
            items.append(
                FriendRequestDTO(
                    request_id=request.id,
                    user_id=other_id,
                    display_name=summary.display_name if summary else "Пользователь",
                    identity_type=summary.identity_type if summary else "unknown",
                    avatar_url=summary.avatar_url if summary else None,
                    created_at=request.created_at,
                )
            )
        return items

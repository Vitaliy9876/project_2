from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.friends.domain.entities import Friendship
from modules.friends.domain.exceptions import (
    AlreadyFriendsError,
    CannotAddSelfError,
    FriendRequestAlreadyExistsError,
    UserNotFoundError,
)

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.friends.infrastructure.repositories import FriendshipRepository


@dataclass(frozen=True, slots=True)
class SendFriendRequestDTO:
    addressee_id: UUID


@dataclass(frozen=True, slots=True)
class FriendRequestCreatedDTO:
    friendship_id: UUID
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    status: str
    created_at: datetime


class SendFriendRequestInteractor:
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

    async def execute(self, dto: SendFriendRequestDTO) -> FriendRequestCreatedDTO:
        requester_id = await self._identity_provider.get_current_user_id()
        if requester_id == dto.addressee_id:
            raise CannotAddSelfError("Нельзя добавить в друзья самого себя")

        summaries = await self._auth_facade.get_user_summaries((dto.addressee_id,))
        addressee = summaries.get(dto.addressee_id)
        if addressee is None:
            raise UserNotFoundError("Пользователь не найден")

        existing = await self._friendships.get_between(requester_id, dto.addressee_id)
        if existing is not None:
            if existing.is_accepted:
                raise AlreadyFriendsError("Вы уже друзья")
            if existing.requester_id == requester_id:
                raise FriendRequestAlreadyExistsError("Заявка уже отправлена")
            raise FriendRequestAlreadyExistsError(
                "Пользователь уже отправил вам заявку. Примите её во входящих"
            )

        friendship = Friendship.create_request(
            requester_id=requester_id,
            addressee_id=dto.addressee_id,
        )
        await self._friendships.add(friendship)
        await self._transaction_manager.commit()

        return FriendRequestCreatedDTO(
            friendship_id=friendship.id,
            user_id=addressee.id,
            display_name=addressee.display_name,
            identity_type=addressee.identity_type,
            avatar_url=addressee.avatar_url,
            status=friendship.status.value,
            created_at=friendship.created_at,
        )

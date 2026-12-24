from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.chats.domain.entities import Chat, ChatMember
from modules.chats.domain.exceptions import (
    CannotChatWithSelfError,
    ChatParticipantNotFoundError,
)

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.chats.infrastructure.repositories import (
        ChatMemberRepository,
        ChatRepository,
    )


@dataclass(frozen=True, slots=True)
class OpenDirectChatDTO:
    user_id: UUID


@dataclass(frozen=True, slots=True)
class DirectChatMemberDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class DirectChatDTO:
    chat_id: UUID
    kind: str
    title: str
    owner_id: UUID | None
    created_at: datetime
    updated_at: datetime
    members: tuple[DirectChatMemberDTO, ...]


class OpenDirectChatInteractor:
    """Открывает существующий личный чат с пользователем или создаёт новый."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._chats = chats
        self._members = members
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: OpenDirectChatDTO) -> DirectChatDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        if actor_id == dto.user_id:
            raise CannotChatWithSelfError("Нельзя начать переписку с самим собой")

        summaries = await self._auth_facade.get_user_summaries((actor_id, dto.user_id))
        peer = summaries.get(dto.user_id)
        if peer is None:
            raise ChatParticipantNotFoundError("Пользователь не найден")

        chat = await self._chats.get_direct_between(actor_id, dto.user_id)
        if chat is None:
            chat = Chat.create_direct(user_a_id=actor_id, user_b_id=dto.user_id)
            await self._chats.add(chat)
            members = (
                ChatMember.create(
                    chat_id=chat.id,
                    user_id=actor_id,
                    now=chat.created_at,
                ),
                ChatMember.create(
                    chat_id=chat.id,
                    user_id=dto.user_id,
                    now=chat.created_at,
                ),
            )
            await self._members.add_many(members)
        else:
            members = tuple(await self._members.list_by_chat(chat.id))

        await self._transaction_manager.commit()

        member_dtos = tuple(
            DirectChatMemberDTO(
                user_id=member.user_id,
                display_name=(
                    summaries[member.user_id].display_name
                    if member.user_id in summaries
                    else "Пользователь"
                ),
                identity_type=(
                    summaries[member.user_id].identity_type
                    if member.user_id in summaries
                    else "unknown"
                ),
                avatar_url=(
                    summaries[member.user_id].avatar_url if member.user_id in summaries else None
                ),
                joined_at=member.joined_at,
            )
            for member in members
        )
        return DirectChatDTO(
            chat_id=chat.id,
            kind=chat.kind.value,
            title=peer.display_name,
            owner_id=chat.owner_id,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
            members=member_dtos,
        )

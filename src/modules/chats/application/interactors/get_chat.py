from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.chats.domain.exceptions import (
    ChatAccessDeniedError,
    ChatNotFoundError,
)

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.chats.infrastructure.repositories import (
        ChatMemberRepository,
        ChatRepository,
    )


@dataclass(frozen=True, slots=True)
class GetChatDTO:
    chat_id: UUID


@dataclass(frozen=True, slots=True)
class ChatMemberDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class ChatDetailsDTO:
    chat_id: UUID
    kind: str
    title: str
    owner_id: UUID | None
    created_at: datetime
    updated_at: datetime
    members: tuple[ChatMemberDTO, ...]


class GetChatInteractor:
    """Возвращает детали чата с участниками (только для участников)."""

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

    async def execute(self, dto: GetChatDTO) -> ChatDetailsDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        chat = await self._chats.get_by_id(dto.chat_id)
        if chat is None:
            raise ChatNotFoundError("Чат не найден")
        if not await self._members.is_member(chat.id, actor_id):
            raise ChatAccessDeniedError("Вы не состоите в этом чате")

        memberships = await self._members.list_by_chat(chat.id)
        summaries = await self._auth_facade.get_user_summaries(
            tuple(dict.fromkeys(member.user_id for member in memberships))
        )

        if chat.is_direct:
            peer_id = chat.direct_peer_id(actor_id)
            peer = summaries.get(peer_id)
            title = peer.display_name if peer is not None else "Личный чат"
        else:
            title = chat.title or "Групповой чат"

        return ChatDetailsDTO(
            chat_id=chat.id,
            kind=chat.kind.value,
            title=title,
            owner_id=chat.owner_id,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
            members=tuple(
                ChatMemberDTO(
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
                        summaries[member.user_id].avatar_url
                        if member.user_id in summaries
                        else None
                    ),
                    joined_at=member.joined_at,
                )
                for member in memberships
            ),
        )

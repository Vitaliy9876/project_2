from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.chats.infrastructure.repositories import (
        ChatRepository,
        MessageRepository,
    )


@dataclass(frozen=True, slots=True)
class ListChatsDTO:
    pass


@dataclass(frozen=True, slots=True)
class ChatLastMessageDTO:
    message_id: UUID
    sender_id: UUID
    sender_display_name: str
    sender_identity_type: str
    sender_avatar_url: str | None
    text: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ChatListItemDTO:
    chat_id: UUID
    kind: str
    title: str
    avatar_url: str | None
    updated_at: datetime
    last_message: ChatLastMessageDTO | None


class ListChatsInteractor:
    """Список чатов текущего пользователя, отсортированный по последней активности."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        messages: MessageRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._chats = chats
        self._messages = messages
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: ListChatsDTO) -> list[ChatListItemDTO]:
        actor_id = await self._identity_provider.get_current_user_id()
        chats = await self._chats.list_for_user(actor_id)
        if not chats:
            return []

        chat_ids = tuple(chat.id for chat in chats)
        last_messages = await self._messages.get_last_for_chats(chat_ids)

        peer_by_chat: dict[UUID, UUID] = {}
        for chat in chats:
            if chat.is_direct:
                peer_by_chat[chat.id] = chat.direct_peer_id(actor_id)

        needed_ids = set(peer_by_chat.values()) | {
            message.sender_id for message in last_messages.values()
        }
        summaries = (
            await self._auth_facade.get_user_summaries(tuple(needed_ids)) if needed_ids else {}
        )

        items: list[ChatListItemDTO] = []
        for chat in chats:
            avatar_url: str | None = None
            if chat.is_direct:
                peer_id = peer_by_chat[chat.id]
                peer = summaries.get(peer_id)
                title = peer.display_name if peer is not None else "Личный чат"
                avatar_url = peer.avatar_url if peer is not None else None
            else:
                title = chat.title or "Групповой чат"

            last = last_messages.get(chat.id)
            last_dto: ChatLastMessageDTO | None = None
            if last is not None:
                sender = summaries.get(last.sender_id)
                last_dto = ChatLastMessageDTO(
                    message_id=last.id,
                    sender_id=last.sender_id,
                    sender_display_name=(
                        sender.display_name if sender is not None else "Пользователь"
                    ),
                    sender_identity_type=(
                        sender.identity_type if sender is not None else "unknown"
                    ),
                    sender_avatar_url=(sender.avatar_url if sender is not None else None),
                    text=last.text,
                    created_at=last.created_at,
                )

            items.append(
                ChatListItemDTO(
                    chat_id=chat.id,
                    kind=chat.kind.value,
                    title=title,
                    avatar_url=avatar_url,
                    updated_at=chat.updated_at,
                    last_message=last_dto,
                )
            )

        return items

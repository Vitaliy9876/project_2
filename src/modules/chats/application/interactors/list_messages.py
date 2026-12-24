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
        MessageRepository,
    )

DEFAULT_MESSAGE_LIMIT = 50
MAX_MESSAGE_LIMIT = 100


@dataclass(frozen=True, slots=True)
class ListMessagesDTO:
    chat_id: UUID
    limit: int = DEFAULT_MESSAGE_LIMIT


@dataclass(frozen=True, slots=True)
class ChatMessageDTO:
    message_id: UUID
    chat_id: UUID
    sender_id: UUID
    sender_display_name: str
    sender_identity_type: str
    sender_avatar_url: str | None
    text: str
    created_at: datetime


class ListMessagesInteractor:
    """Последние сообщения чата в хронологическом порядке (только для участников)."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        messages: MessageRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._chats = chats
        self._members = members
        self._messages = messages
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: ListMessagesDTO) -> list[ChatMessageDTO]:
        actor_id = await self._identity_provider.get_current_user_id()
        chat = await self._chats.get_by_id(dto.chat_id)
        if chat is None:
            raise ChatNotFoundError("Чат не найден")
        if not await self._members.is_member(chat.id, actor_id):
            raise ChatAccessDeniedError("Вы не состоите в этом чате")

        limit = min(max(dto.limit, 1), MAX_MESSAGE_LIMIT)
        messages = await self._messages.list_latest(chat.id, limit=limit)
        summaries = await self._auth_facade.get_user_summaries(
            tuple(dict.fromkeys(message.sender_id for message in messages))
        )

        items: list[ChatMessageDTO] = []
        for message in messages:
            sender = summaries.get(message.sender_id)
            items.append(
                ChatMessageDTO(
                    message_id=message.id,
                    chat_id=message.chat_id,
                    sender_id=message.sender_id,
                    sender_display_name=(
                        sender.display_name if sender is not None else "Пользователь"
                    ),
                    sender_identity_type=(
                        sender.identity_type if sender is not None else "unknown"
                    ),
                    sender_avatar_url=(sender.avatar_url if sender is not None else None),
                    text=message.text,
                    created_at=message.created_at,
                )
            )
        return items

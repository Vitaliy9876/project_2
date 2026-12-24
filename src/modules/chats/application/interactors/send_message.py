from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.chats.domain.entities import Message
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


@dataclass(frozen=True, slots=True)
class SendMessageDTO:
    chat_id: UUID
    text: str


@dataclass(frozen=True, slots=True)
class SentMessageDTO:
    message_id: UUID
    chat_id: UUID
    sender_id: UUID
    sender_display_name: str
    sender_identity_type: str
    sender_avatar_url: str | None
    text: str
    created_at: datetime


class SendMessageInteractor:
    """Отправляет сообщение в чат от имени текущего пользователя."""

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

    async def execute(self, dto: SendMessageDTO) -> SentMessageDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        chat = await self._chats.get_by_id(dto.chat_id)
        if chat is None:
            raise ChatNotFoundError("Чат не найден")
        if not await self._members.is_member(chat.id, actor_id):
            raise ChatAccessDeniedError("Вы не состоите в этом чате")

        message = Message.create(
            chat_id=chat.id,
            sender_id=actor_id,
            text=dto.text,
        )
        await self._messages.add(message)
        chat.touch(now=message.created_at)
        await self._chats.update(chat)

        summaries = await self._auth_facade.get_user_summaries((actor_id,))
        summary = summaries.get(actor_id)
        await self._transaction_manager.commit()

        return SentMessageDTO(
            message_id=message.id,
            chat_id=message.chat_id,
            sender_id=message.sender_id,
            sender_display_name=(summary.display_name if summary is not None else "Пользователь"),
            sender_identity_type=(summary.identity_type if summary is not None else "unknown"),
            sender_avatar_url=(summary.avatar_url if summary is not None else None),
            text=message.text,
            created_at=message.created_at,
        )

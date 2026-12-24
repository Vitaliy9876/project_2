from uuid import UUID

from modules.chats.application.interactors.get_chat import (
    ChatDetailsDTO,
    ChatMemberDTO,
    GetChatDTO,
    GetChatInteractor,
)

__all__ = ["ChatDetailsDTO", "ChatMemberDTO", "ChatsFacade"]


class ChatsFacade:
    """Публичный интерфейс модуля чатов для других модулей."""

    def __init__(self, get_chat: GetChatInteractor) -> None:
        self._get_chat = get_chat

    async def get_chat(self, chat_id: UUID) -> ChatDetailsDTO:
        return await self._get_chat.execute(GetChatDTO(chat_id=chat_id))

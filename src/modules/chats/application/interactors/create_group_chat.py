from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.chats.domain.entities import Chat, ChatMember
from modules.chats.domain.exceptions import ChatParticipantNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.chats.infrastructure.repositories import (
        ChatMemberRepository,
        ChatRepository,
    )


@dataclass(frozen=True, slots=True)
class CreateGroupChatDTO:
    title: str
    member_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class GroupChatMemberDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class CreatedGroupChatDTO:
    chat_id: UUID
    kind: str
    title: str
    owner_id: UUID | None
    created_at: datetime
    updated_at: datetime
    members: tuple[GroupChatMemberDTO, ...]


class CreateGroupChatInteractor:
    """Создаёт групповой чат от имени текущего пользователя."""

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

    async def execute(self, dto: CreateGroupChatDTO) -> CreatedGroupChatDTO:
        owner_id = await self._identity_provider.get_current_user_id()
        chat = Chat.create_group(
            owner_id=owner_id,
            title=dto.title,
            member_ids=dto.member_ids,
        )
        other_ids = tuple(
            dict.fromkeys(member_id for member_id in dto.member_ids if member_id != owner_id)
        )

        other_summaries = await self._auth_facade.get_user_summaries(other_ids)
        if any(member_id not in other_summaries for member_id in other_ids):
            raise ChatParticipantNotFoundError("Один или несколько участников не найдены")

        participant_ids = (owner_id, *other_ids)
        await self._chats.add(chat)
        await self._members.add_many(
            tuple(
                ChatMember.create(
                    chat_id=chat.id,
                    user_id=user_id,
                    now=chat.created_at,
                )
                for user_id in participant_ids
            )
        )
        summaries = await self._auth_facade.get_user_summaries(participant_ids)
        await self._transaction_manager.commit()

        member_dtos = tuple(
            GroupChatMemberDTO(
                user_id=user_id,
                display_name=(
                    summaries[user_id].display_name if user_id in summaries else "Пользователь"
                ),
                identity_type=(
                    summaries[user_id].identity_type if user_id in summaries else "unknown"
                ),
                avatar_url=(summaries[user_id].avatar_url if user_id in summaries else None),
                joined_at=chat.created_at,
            )
            for user_id in participant_ids
        )
        return CreatedGroupChatDTO(
            chat_id=chat.id,
            kind=chat.kind.value,
            title=chat.title or "Групповой чат",
            owner_id=chat.owner_id,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
            members=member_dtos,
        )

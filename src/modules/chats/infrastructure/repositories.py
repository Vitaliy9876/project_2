from abc import ABC, abstractmethod
from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from modules.chats.domain.entities import Chat, ChatMember, Message
from modules.chats.domain.exceptions import DirectChatAlreadyExistsError
from modules.chats.domain.value_objects import ChatKind
from modules.chats.infrastructure.tables import (
    CHAT_MEMBERS_TABLE,
    CHATS_TABLE,
    MESSAGES_TABLE,
)

# ---------------------------------------------------------------------------
# Интерфейсы репозиториев и их SQLAlchemy-реализации лежат в одном файле.
# ---------------------------------------------------------------------------


class ChatRepository(ABC):
    @abstractmethod
    async def add(self, chat: Chat) -> None: ...

    @abstractmethod
    async def get_by_id(self, chat_id: UUID) -> Chat | None: ...

    @abstractmethod
    async def get_direct_between(self, user_a: UUID, user_b: UUID) -> Chat | None: ...

    @abstractmethod
    async def update(self, chat: Chat) -> None: ...

    @abstractmethod
    async def list_for_user(self, user_id: UUID) -> list[Chat]: ...


class ChatMemberRepository(ABC):
    @abstractmethod
    async def add_many(self, members: Sequence[ChatMember]) -> None: ...

    @abstractmethod
    async def is_member(self, chat_id: UUID, user_id: UUID) -> bool: ...

    @abstractmethod
    async def list_by_chat(self, chat_id: UUID) -> list[ChatMember]: ...

    @abstractmethod
    async def list_by_chats(self, chat_ids: Collection[UUID]) -> list[ChatMember]: ...


class MessageRepository(ABC):
    @abstractmethod
    async def add(self, message: Message) -> None: ...

    @abstractmethod
    async def list_latest(self, chat_id: UUID, *, limit: int) -> list[Message]: ...

    @abstractmethod
    async def get_last_for_chats(self, chat_ids: Collection[UUID]) -> dict[UUID, Message]: ...


def _as_utc(value: datetime) -> datetime:
    """PostgreSQL возвращает aware datetime, SQLite в тестах — naive."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _restore_chat(row: Mapping) -> Chat:
    chat = object.__new__(Chat)
    chat._id = row["id"]
    chat._kind = ChatKind(row["kind"])
    chat._title = row["title"]
    chat._owner_id = row["owner_id"]
    chat._direct_user_low_id = row["direct_user_low_id"]
    chat._direct_user_high_id = row["direct_user_high_id"]
    chat._created_at = _as_utc(row["created_at"])
    chat._updated_at = _as_utc(row["updated_at"])
    return chat


def _restore_member(row: Mapping) -> ChatMember:
    member = object.__new__(ChatMember)
    member._chat_id = row["chat_id"]
    member._user_id = row["user_id"]
    member._joined_at = _as_utc(row["joined_at"])
    return member


def _restore_message(row: Mapping) -> Message:
    message = object.__new__(Message)
    message._id = row["id"]
    message._chat_id = row["chat_id"]
    message._sender_id = row["sender_id"]
    message._text = row["text"]
    message._created_at = _as_utc(row["created_at"])
    return message


def _is_unique_violation(error: IntegrityError) -> bool:
    original = getattr(error, "orig", None)
    if getattr(original, "sqlstate", None) == "23505":
        return True
    return "unique" in str(error).lower()


class SqlAlchemyChatRepository(ChatRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, chat: Chat) -> None:
        try:
            await self._connection.execute(
                insert(CHATS_TABLE).values(
                    id=chat.id,
                    kind=chat.kind.value,
                    title=chat.title,
                    owner_id=chat.owner_id,
                    direct_user_low_id=chat.direct_user_low_id,
                    direct_user_high_id=chat.direct_user_high_id,
                    created_at=chat.created_at,
                    updated_at=chat.updated_at,
                )
            )
        except IntegrityError as error:
            if _is_unique_violation(error):
                raise DirectChatAlreadyExistsError("Личный чат уже существует") from error
            raise

    async def get_by_id(self, chat_id: UUID) -> Chat | None:
        result = await self._connection.execute(
            select(CHATS_TABLE).where(CHATS_TABLE.c.id == chat_id)
        )
        row = result.mappings().one_or_none()
        return _restore_chat(row) if row is not None else None

    async def get_direct_between(self, user_a: UUID, user_b: UUID) -> Chat | None:
        if user_a == user_b:
            return None
        low_id, high_id = sorted((user_a, user_b))
        result = await self._connection.execute(
            select(CHATS_TABLE).where(
                CHATS_TABLE.c.kind == ChatKind.DIRECT.value,
                CHATS_TABLE.c.direct_user_low_id == low_id,
                CHATS_TABLE.c.direct_user_high_id == high_id,
            )
        )
        row = result.mappings().one_or_none()
        return _restore_chat(row) if row is not None else None

    async def update(self, chat: Chat) -> None:
        await self._connection.execute(
            update(CHATS_TABLE)
            .where(CHATS_TABLE.c.id == chat.id)
            .values(
                title=chat.title,
                updated_at=chat.updated_at,
            )
        )

    async def list_for_user(self, user_id: UUID) -> list[Chat]:
        result = await self._connection.execute(
            select(CHATS_TABLE)
            .join(
                CHAT_MEMBERS_TABLE,
                CHAT_MEMBERS_TABLE.c.chat_id == CHATS_TABLE.c.id,
            )
            .where(CHAT_MEMBERS_TABLE.c.user_id == user_id)
            .order_by(CHATS_TABLE.c.updated_at.desc(), CHATS_TABLE.c.id.desc())
        )
        return [_restore_chat(row) for row in result.mappings().all()]


class SqlAlchemyChatMemberRepository(ChatMemberRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add_many(self, members: Sequence[ChatMember]) -> None:
        if not members:
            return
        await self._connection.execute(
            insert(CHAT_MEMBERS_TABLE),
            [
                {
                    "chat_id": member.chat_id,
                    "user_id": member.user_id,
                    "joined_at": member.joined_at,
                }
                for member in members
            ],
        )

    async def is_member(self, chat_id: UUID, user_id: UUID) -> bool:
        result = await self._connection.execute(
            select(CHAT_MEMBERS_TABLE.c.user_id)
            .where(
                CHAT_MEMBERS_TABLE.c.chat_id == chat_id,
                CHAT_MEMBERS_TABLE.c.user_id == user_id,
            )
            .limit(1)
        )
        return result.first() is not None

    async def list_by_chat(self, chat_id: UUID) -> list[ChatMember]:
        result = await self._connection.execute(
            select(CHAT_MEMBERS_TABLE)
            .where(CHAT_MEMBERS_TABLE.c.chat_id == chat_id)
            .order_by(CHAT_MEMBERS_TABLE.c.joined_at, CHAT_MEMBERS_TABLE.c.user_id)
        )
        return [_restore_member(row) for row in result.mappings().all()]

    async def list_by_chats(self, chat_ids: Collection[UUID]) -> list[ChatMember]:
        unique_chat_ids = tuple(dict.fromkeys(chat_ids))
        if not unique_chat_ids:
            return []
        result = await self._connection.execute(
            select(CHAT_MEMBERS_TABLE)
            .where(CHAT_MEMBERS_TABLE.c.chat_id.in_(unique_chat_ids))
            .order_by(CHAT_MEMBERS_TABLE.c.joined_at, CHAT_MEMBERS_TABLE.c.user_id)
        )
        return [_restore_member(row) for row in result.mappings().all()]


class SqlAlchemyMessageRepository(MessageRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, message: Message) -> None:
        await self._connection.execute(
            insert(MESSAGES_TABLE).values(
                id=message.id,
                chat_id=message.chat_id,
                sender_id=message.sender_id,
                text=message.text,
                created_at=message.created_at,
            )
        )

    async def list_latest(self, chat_id: UUID, *, limit: int) -> list[Message]:
        result = await self._connection.execute(
            select(MESSAGES_TABLE)
            .where(MESSAGES_TABLE.c.chat_id == chat_id)
            .order_by(MESSAGES_TABLE.c.created_at.desc(), MESSAGES_TABLE.c.id.desc())
            .limit(limit)
        )
        messages = [_restore_message(row) for row in result.mappings().all()]
        messages.reverse()
        return messages

    async def get_last_for_chats(self, chat_ids: Collection[UUID]) -> dict[UUID, Message]:
        unique_chat_ids = tuple(dict.fromkeys(chat_ids))
        if not unique_chat_ids:
            return {}
        ranked = (
            select(
                MESSAGES_TABLE,
                func.row_number()
                .over(
                    partition_by=MESSAGES_TABLE.c.chat_id,
                    order_by=(
                        MESSAGES_TABLE.c.created_at.desc(),
                        MESSAGES_TABLE.c.id.desc(),
                    ),
                )
                .label("row_number"),
            )
            .where(MESSAGES_TABLE.c.chat_id.in_(unique_chat_ids))
            .subquery()
        )
        result = await self._connection.execute(select(ranked).where(ranked.c.row_number == 1))
        last_by_chat: dict[UUID, Message] = {}
        for row in result.mappings().all():
            message = _restore_message(row)
            last_by_chat[message.chat_id] = message
        return last_by_chat


__all__ = [
    "ChatMemberRepository",
    "ChatRepository",
    "MessageRepository",
    "SqlAlchemyChatMemberRepository",
    "SqlAlchemyChatRepository",
    "SqlAlchemyMessageRepository",
]

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from modules.chats.domain.exceptions import (
    CannotChatWithSelfError,
    ChatAccessDeniedError,
    InvalidChatTitleError,
    InvalidGroupMembersError,
    InvalidMessageTextError,
)
from modules.chats.domain.value_objects import ChatKind

CHAT_TITLE_MAX_LENGTH = 100
MESSAGE_TEXT_MAX_LENGTH = 2000
MIN_GROUP_PARTICIPANTS = 3


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Chat:
    """Чат: личная переписка двух пользователей или группа.

    Создаётся только через ``Chat.create_direct`` / ``Chat.create_group``;
    инфраструктура восстанавливает объект из БД напрямую.
    """

    _id: UUID
    _kind: ChatKind
    _title: str | None
    _owner_id: UUID | None
    _direct_user_low_id: UUID | None
    _direct_user_high_id: UUID | None
    _created_at: datetime
    _updated_at: datetime

    @classmethod
    def create_direct(
        cls,
        *,
        user_a_id: UUID,
        user_b_id: UUID,
        now: datetime | None = None,
    ) -> "Chat":
        if user_a_id == user_b_id:
            raise CannotChatWithSelfError("Нельзя начать переписку с самим собой")

        timestamp = now or _utc_now()
        low_id, high_id = sorted((user_a_id, user_b_id))

        chat = object.__new__(cls)
        chat._id = uuid4()
        chat._kind = ChatKind.DIRECT
        chat._title = None
        chat._owner_id = None
        chat._direct_user_low_id = low_id
        chat._direct_user_high_id = high_id
        chat._created_at = timestamp
        chat._updated_at = timestamp
        return chat

    @classmethod
    def create_group(
        cls,
        *,
        owner_id: UUID,
        title: str,
        member_ids: Sequence[UUID],
        now: datetime | None = None,
    ) -> "Chat":
        normalized_title = title.strip()
        if not normalized_title or len(normalized_title) > CHAT_TITLE_MAX_LENGTH:
            raise InvalidChatTitleError(
                f"Название чата должно содержать от 1 до {CHAT_TITLE_MAX_LENGTH} символов"
            )

        other_member_ids = tuple(dict.fromkeys(uid for uid in member_ids if uid != owner_id))
        if len(other_member_ids) + 1 < MIN_GROUP_PARTICIPANTS:
            raise InvalidGroupMembersError(
                "Для группового чата нужно выбрать минимум двух других участников"
            )

        timestamp = now or _utc_now()
        chat = object.__new__(cls)
        chat._id = uuid4()
        chat._kind = ChatKind.GROUP
        chat._title = normalized_title
        chat._owner_id = owner_id
        chat._direct_user_low_id = None
        chat._direct_user_high_id = None
        chat._created_at = timestamp
        chat._updated_at = timestamp
        return chat

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def kind(self) -> ChatKind:
        return self._kind

    @property
    def title(self) -> str | None:
        return self._title

    @property
    def owner_id(self) -> UUID | None:
        return self._owner_id

    @property
    def direct_user_low_id(self) -> UUID | None:
        return self._direct_user_low_id

    @property
    def direct_user_high_id(self) -> UUID | None:
        return self._direct_user_high_id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def is_direct(self) -> bool:
        return self._kind is ChatKind.DIRECT

    @property
    def is_group(self) -> bool:
        return self._kind is ChatKind.GROUP

    def direct_peer_id(self, user_id: UUID) -> UUID:
        if self._kind is not ChatKind.DIRECT:
            raise ChatAccessDeniedError("Чат не является личным")
        if user_id == self._direct_user_low_id:
            assert self._direct_user_high_id is not None
            return self._direct_user_high_id
        if user_id == self._direct_user_high_id:
            assert self._direct_user_low_id is not None
            return self._direct_user_low_id
        raise ChatAccessDeniedError("Пользователь не участвует в личном чате")

    def touch(self, now: datetime | None = None) -> None:
        """Обновляет время последней активности чата (например, после сообщения)."""
        self._updated_at = now or _utc_now()


class ChatMember:
    """Участие пользователя в чате."""

    _chat_id: UUID
    _user_id: UUID
    _joined_at: datetime

    @classmethod
    def create(
        cls,
        *,
        chat_id: UUID,
        user_id: UUID,
        now: datetime | None = None,
    ) -> "ChatMember":
        member = object.__new__(cls)
        member._chat_id = chat_id
        member._user_id = user_id
        member._joined_at = now or _utc_now()
        return member

    @property
    def chat_id(self) -> UUID:
        return self._chat_id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def joined_at(self) -> datetime:
        return self._joined_at


class Message:
    """Сообщение в чате."""

    _id: UUID
    _chat_id: UUID
    _sender_id: UUID
    _text: str
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        chat_id: UUID,
        sender_id: UUID,
        text: str,
        now: datetime | None = None,
    ) -> "Message":
        normalized_text = text.strip()
        if not normalized_text or len(normalized_text) > MESSAGE_TEXT_MAX_LENGTH:
            raise InvalidMessageTextError(
                f"Сообщение должно содержать от 1 до {MESSAGE_TEXT_MAX_LENGTH} символов"
            )

        message = object.__new__(cls)
        message._id = uuid4()
        message._chat_id = chat_id
        message._sender_id = sender_id
        message._text = normalized_text
        message._created_at = now or _utc_now()
        return message

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def chat_id(self) -> UUID:
        return self._chat_id

    @property
    def sender_id(self) -> UUID:
        return self._sender_id

    @property
    def text(self) -> str:
        return self._text

    @property
    def created_at(self) -> datetime:
        return self._created_at

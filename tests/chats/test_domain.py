from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from modules.chats.domain.entities import (
    CHAT_TITLE_MAX_LENGTH,
    MESSAGE_TEXT_MAX_LENGTH,
    Chat,
    ChatMember,
    Message,
)
from modules.chats.domain.exceptions import (
    CannotChatWithSelfError,
    ChatAccessDeniedError,
    InvalidChatTitleError,
    InvalidGroupMembersError,
    InvalidMessageTextError,
)
from modules.chats.domain.value_objects import ChatKind


def test_direct_chat_has_canonical_pair_and_peer_resolution() -> None:
    alice_id = uuid4()
    bob_id = uuid4()
    now = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)

    chat = Chat.create_direct(user_a_id=bob_id, user_b_id=alice_id, now=now)

    assert chat.kind is ChatKind.DIRECT
    assert chat.is_direct
    assert not chat.is_group
    assert chat.title is None
    assert chat.owner_id is None
    assert chat.direct_user_low_id is not None
    assert chat.direct_user_high_id is not None
    assert chat.direct_user_low_id < chat.direct_user_high_id
    assert chat.direct_peer_id(alice_id) == bob_id
    assert chat.direct_peer_id(bob_id) == alice_id
    assert chat.created_at == now
    assert chat.updated_at == now

    later = now + timedelta(minutes=5)
    chat.touch(now=later)
    assert chat.updated_at == later
    assert chat.created_at == now

    with pytest.raises(ChatAccessDeniedError):
        chat.direct_peer_id(uuid4())

    with pytest.raises(CannotChatWithSelfError):
        Chat.create_direct(user_a_id=alice_id, user_b_id=alice_id)


def test_group_chat_validates_title_and_minimum_participants() -> None:
    owner_id = uuid4()
    bob_id = uuid4()
    charlie_id = uuid4()

    chat = Chat.create_group(
        owner_id=owner_id,
        title="  Проект по базам данных  ",
        member_ids=[owner_id, bob_id, charlie_id, bob_id],
    )

    assert chat.kind is ChatKind.GROUP
    assert chat.is_group
    assert not chat.is_direct
    assert chat.title == "Проект по базам данных"
    assert chat.owner_id == owner_id
    assert chat.direct_user_low_id is None
    assert chat.direct_user_high_id is None

    with pytest.raises(ChatAccessDeniedError):
        chat.direct_peer_id(owner_id)

    for bad_title in ("", "   ", "x" * (CHAT_TITLE_MAX_LENGTH + 1)):
        with pytest.raises(InvalidChatTitleError):
            Chat.create_group(owner_id=owner_id, title=bad_title, member_ids=[bob_id, charlie_id])

    with pytest.raises(InvalidGroupMembersError):
        Chat.create_group(owner_id=owner_id, title="Группа", member_ids=[])
    with pytest.raises(InvalidGroupMembersError):
        Chat.create_group(owner_id=owner_id, title="Группа", member_ids=[bob_id])
    with pytest.raises(InvalidGroupMembersError):
        Chat.create_group(owner_id=owner_id, title="Группа", member_ids=[owner_id, bob_id])
    with pytest.raises(InvalidGroupMembersError):
        Chat.create_group(owner_id=owner_id, title="Группа", member_ids=[bob_id, bob_id])


def test_chat_member_and_message_creation() -> None:
    chat_id = uuid4()
    sender_id = uuid4()
    now = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)

    member = ChatMember.create(chat_id=chat_id, user_id=sender_id, now=now)
    assert member.chat_id == chat_id
    assert member.user_id == sender_id
    assert member.joined_at == now

    message = Message.create(
        chat_id=chat_id,
        sender_id=sender_id,
        text="  Привет!  ",
        now=now,
    )
    assert message.chat_id == chat_id
    assert message.sender_id == sender_id
    assert message.text == "Привет!"
    assert message.created_at == now

    for bad_text in ("", "   ", "x" * (MESSAGE_TEXT_MAX_LENGTH + 1)):
        with pytest.raises(InvalidMessageTextError):
            Message.create(chat_id=chat_id, sender_id=sender_id, text=bad_text)

    max_message = Message.create(
        chat_id=chat_id,
        sender_id=sender_id,
        text="x" * MESSAGE_TEXT_MAX_LENGTH,
    )
    assert len(max_message.text) == MESSAGE_TEXT_MAX_LENGTH

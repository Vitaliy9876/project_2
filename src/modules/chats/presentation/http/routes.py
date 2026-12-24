from datetime import datetime
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, Query, status

from modules.chats.application.interactors.create_group_chat import (
    CreateGroupChatDTO,
    CreateGroupChatInteractor,
)
from modules.chats.application.interactors.get_chat import (
    GetChatDTO,
    GetChatInteractor,
)
from modules.chats.application.interactors.list_chats import (
    ListChatsDTO,
    ListChatsInteractor,
)
from modules.chats.application.interactors.list_messages import (
    DEFAULT_MESSAGE_LIMIT,
    MAX_MESSAGE_LIMIT,
    ListMessagesDTO,
    ListMessagesInteractor,
)
from modules.chats.application.interactors.open_direct_chat import (
    OpenDirectChatDTO,
    OpenDirectChatInteractor,
)
from modules.chats.application.interactors.send_message import (
    SendMessageDTO,
    SendMessageInteractor,
)
from modules.chats.presentation.http.schemas import (
    ChatListResponse,
    ChatMemberResponse,
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatResponse,
    ChatSummaryResponse,
    ChatUserResponse,
    CreateGroupChatRequest,
    OpenDirectChatRequest,
    SendMessageRequest,
)

router = APIRouter(prefix="/chats", tags=["chats"])


def _chat_response(
    chat_id: UUID,
    kind: str,
    title: str,
    owner_id: UUID | None,
    created_at: datetime,
    updated_at: datetime,
    members: list[ChatMemberResponse] | tuple[ChatMemberResponse, ...],
) -> ChatResponse:
    return ChatResponse(
        id=chat_id,
        kind=kind,
        title=title,
        owner_id=owner_id,
        created_at=created_at,
        updated_at=updated_at,
        members=list(members),
    )


def _message_response(
    message_id: UUID,
    chat_id: UUID,
    sender_id: UUID,
    sender_display_name: str,
    sender_identity_type: str,
    text: str,
    created_at: datetime,
    *,
    sender_avatar_url: str | None = None,
) -> ChatMessageResponse:
    return ChatMessageResponse(
        id=message_id,
        chat_id=chat_id,
        sender=ChatUserResponse(
            id=sender_id,
            display_name=sender_display_name,
            identity_type=sender_identity_type,
            avatar_url=sender_avatar_url,
        ),
        text=text,
        created_at=created_at,
    )


@router.get(
    "",
    response_model=ChatListResponse,
    summary="Список чатов текущего пользователя",
)
@inject
async def list_chats(
    interactor: FromDishka[ListChatsInteractor],
) -> ChatListResponse:
    chats = await interactor.execute(ListChatsDTO())
    return ChatListResponse(
        items=[
            ChatSummaryResponse(
                id=chat.chat_id,
                kind=chat.kind,
                title=chat.title,
                avatar_url=chat.avatar_url,
                updated_at=chat.updated_at,
                last_message=(
                    _message_response(
                        message_id=chat.last_message.message_id,
                        chat_id=chat.chat_id,
                        sender_id=chat.last_message.sender_id,
                        sender_display_name=chat.last_message.sender_display_name,
                        sender_identity_type=chat.last_message.sender_identity_type,
                        text=chat.last_message.text,
                        created_at=chat.last_message.created_at,
                        sender_avatar_url=chat.last_message.sender_avatar_url,
                    )
                    if chat.last_message is not None
                    else None
                ),
            )
            for chat in chats
        ]
    )


@router.post(
    "/direct",
    response_model=ChatResponse,
    summary="Открыть или создать личный чат с пользователем",
)
@inject
async def open_direct_chat(
    payload: OpenDirectChatRequest,
    interactor: FromDishka[OpenDirectChatInteractor],
) -> ChatResponse:
    result = await interactor.execute(OpenDirectChatDTO(user_id=payload.user_id))
    return _chat_response(
        chat_id=result.chat_id,
        kind=result.kind,
        title=result.title,
        owner_id=result.owner_id,
        created_at=result.created_at,
        updated_at=result.updated_at,
        members=[
            ChatMemberResponse(
                user_id=member.user_id,
                display_name=member.display_name,
                identity_type=member.identity_type,
                avatar_url=member.avatar_url,
                joined_at=member.joined_at,
            )
            for member in result.members
        ],
    )


@router.post(
    "/groups",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать групповой чат",
)
@inject
async def create_group_chat(
    payload: CreateGroupChatRequest,
    interactor: FromDishka[CreateGroupChatInteractor],
) -> ChatResponse:
    result = await interactor.execute(
        CreateGroupChatDTO(
            title=payload.title,
            member_ids=tuple(payload.member_ids),
        )
    )
    return _chat_response(
        chat_id=result.chat_id,
        kind=result.kind,
        title=result.title,
        owner_id=result.owner_id,
        created_at=result.created_at,
        updated_at=result.updated_at,
        members=[
            ChatMemberResponse(
                user_id=member.user_id,
                display_name=member.display_name,
                identity_type=member.identity_type,
                avatar_url=member.avatar_url,
                joined_at=member.joined_at,
            )
            for member in result.members
        ],
    )


@router.get(
    "/{chat_id}",
    response_model=ChatResponse,
    summary="Детали чата и список участников",
)
@inject
async def get_chat(
    chat_id: UUID,
    interactor: FromDishka[GetChatInteractor],
) -> ChatResponse:
    result = await interactor.execute(GetChatDTO(chat_id=chat_id))
    return _chat_response(
        chat_id=result.chat_id,
        kind=result.kind,
        title=result.title,
        owner_id=result.owner_id,
        created_at=result.created_at,
        updated_at=result.updated_at,
        members=[
            ChatMemberResponse(
                user_id=member.user_id,
                display_name=member.display_name,
                identity_type=member.identity_type,
                avatar_url=member.avatar_url,
                joined_at=member.joined_at,
            )
            for member in result.members
        ],
    )


@router.get(
    "/{chat_id}/messages",
    response_model=ChatMessageListResponse,
    summary="Последние сообщения чата",
)
@inject
async def list_messages(
    chat_id: UUID,
    interactor: FromDishka[ListMessagesInteractor],
    limit: int = Query(default=DEFAULT_MESSAGE_LIMIT, ge=1, le=MAX_MESSAGE_LIMIT),
) -> ChatMessageListResponse:
    messages = await interactor.execute(ListMessagesDTO(chat_id=chat_id, limit=limit))
    return ChatMessageListResponse(
        items=[
            _message_response(
                message_id=message.message_id,
                chat_id=message.chat_id,
                sender_id=message.sender_id,
                sender_display_name=message.sender_display_name,
                sender_identity_type=message.sender_identity_type,
                text=message.text,
                created_at=message.created_at,
                sender_avatar_url=message.sender_avatar_url,
            )
            for message in messages
        ]
    )


@router.post(
    "/{chat_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Отправить сообщение в чат",
)
@inject
async def send_message(
    chat_id: UUID,
    payload: SendMessageRequest,
    interactor: FromDishka[SendMessageInteractor],
) -> ChatMessageResponse:
    result = await interactor.execute(SendMessageDTO(chat_id=chat_id, text=payload.text))
    return _message_response(
        message_id=result.message_id,
        chat_id=result.chat_id,
        sender_id=result.sender_id,
        sender_display_name=result.sender_display_name,
        sender_identity_type=result.sender_identity_type,
        text=result.text,
        created_at=result.created_at,
        sender_avatar_url=result.sender_avatar_url,
    )

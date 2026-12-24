from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class OpenDirectChatRequest(BaseModel):
    user_id: UUID


class CreateGroupChatRequest(BaseModel):
    title: str
    member_ids: list[UUID]


class SendMessageRequest(BaseModel):
    text: str


class ChatUserResponse(BaseModel):
    id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None = None


class ChatMemberResponse(BaseModel):
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None = None
    joined_at: datetime


class ChatResponse(BaseModel):
    id: UUID
    kind: str
    title: str
    owner_id: UUID | None
    created_at: datetime
    updated_at: datetime
    members: list[ChatMemberResponse]


class ChatMessageResponse(BaseModel):
    id: UUID
    chat_id: UUID
    sender: ChatUserResponse
    text: str
    created_at: datetime


class ChatMessageListResponse(BaseModel):
    items: list[ChatMessageResponse]


class ChatSummaryResponse(BaseModel):
    id: UUID
    kind: str
    title: str
    avatar_url: str | None = None
    updated_at: datetime
    last_message: ChatMessageResponse | None


class ChatListResponse(BaseModel):
    items: list[ChatSummaryResponse]

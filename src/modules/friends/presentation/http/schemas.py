from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class SendFriendRequestRequest(BaseModel):
    user_id: UUID


class FriendUserResponse(BaseModel):
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None = None


class FriendRequestCreatedResponse(BaseModel):
    id: UUID
    user: FriendUserResponse
    status: str
    created_at: datetime


class FriendResponse(BaseModel):
    friendship_id: UUID
    user: FriendUserResponse
    since: datetime


class FriendListResponse(BaseModel):
    items: list[FriendResponse]


class FriendRequestResponse(BaseModel):
    id: UUID
    user: FriendUserResponse
    created_at: datetime


class FriendRequestListResponse(BaseModel):
    items: list[FriendRequestResponse]


class FriendshipStatusResponse(BaseModel):
    user_id: UUID
    status: str
    friendship_id: UUID | None
    since: datetime | None

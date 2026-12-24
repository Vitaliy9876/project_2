from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CreatePostRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class FeedAuthorResponse(BaseModel):
    id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None = None


class FeedPostResponse(BaseModel):
    id: UUID
    author: FeedAuthorResponse
    text: str
    created_at: datetime
    likes_count: int = 0
    comments_count: int = 0
    liked_by_me: bool = False


class FeedResponse(BaseModel):
    items: list[FeedPostResponse]


class PostLikeResponse(BaseModel):
    post_id: UUID
    likes_count: int
    liked_by_me: bool


class CreateCommentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class CommentResponse(BaseModel):
    id: UUID
    post_id: UUID
    author: FeedAuthorResponse
    text: str
    created_at: datetime


class CommentListResponse(BaseModel):
    items: list[CommentResponse]

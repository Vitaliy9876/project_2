from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.feed.infrastructure.repositories import (
        PostCommentRepository,
        PostLikeRepository,
        PostRepository,
    )
    from modules.friends.presentation.facade import FriendsFacade

DEFAULT_FEED_LIMIT = 50
MAX_FEED_LIMIT = 100


@dataclass(frozen=True, slots=True)
class ListFeedDTO:
    limit: int = DEFAULT_FEED_LIMIT
    friends_only: bool = False


@dataclass(frozen=True, slots=True)
class FeedPostDTO:
    post_id: UUID
    author_id: UUID
    author_display_name: str
    author_identity_type: str
    author_avatar_url: str | None
    text: str
    created_at: datetime
    likes_count: int
    comments_count: int
    liked_by_me: bool


class ListFeedInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        comments: PostCommentRepository,
        auth_facade: AuthFacade,
        friends_facade: FriendsFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._posts = posts
        self._likes = likes
        self._comments = comments
        self._auth_facade = auth_facade
        self._friends_facade = friends_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: ListFeedDTO) -> list[FeedPostDTO]:
        current_user_id = await self._identity_provider.get_current_user_id()
        limit = min(max(dto.limit, 1), MAX_FEED_LIMIT)

        author_ids: tuple[UUID, ...] | None = None
        if dto.friends_only:
            friend_ids = await self._friends_facade.get_friend_ids(current_user_id)
            author_ids = (current_user_id, *friend_ids)

        posts = await self._posts.list_latest(limit=limit, author_ids=author_ids)
        summaries = await self._auth_facade.get_user_summaries(
            tuple(dict.fromkeys(post.author_id for post in posts))
        )
        post_ids = tuple(post.id for post in posts)
        likes_by_post = await self._likes.count_by_posts(post_ids)
        comments_by_post = await self._comments.count_by_posts(post_ids)
        liked_post_ids = await self._likes.liked_post_ids(current_user_id, post_ids)

        items: list[FeedPostDTO] = []
        for post in posts:
            summary = summaries.get(post.author_id)
            items.append(
                FeedPostDTO(
                    post_id=post.id,
                    author_id=post.author_id,
                    author_display_name=summary.display_name if summary else "Пользователь",
                    author_identity_type=summary.identity_type if summary else "unknown",
                    author_avatar_url=summary.avatar_url if summary else None,
                    text=post.text,
                    created_at=post.created_at,
                    likes_count=likes_by_post.get(post.id, 0),
                    comments_count=comments_by_post.get(post.id, 0),
                    liked_by_me=post.id in liked_post_ids,
                )
            )
        return items

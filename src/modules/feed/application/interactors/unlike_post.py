from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.feed.domain.exceptions import PostNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.feed.infrastructure.repositories import (
        PostLikeRepository,
        PostRepository,
    )


@dataclass(frozen=True, slots=True)
class UnlikePostDTO:
    post_id: UUID


@dataclass(frozen=True, slots=True)
class PostUnlikeResultDTO:
    post_id: UUID
    likes_count: int
    liked_by_me: bool


class UnlikePostInteractor:
    """Убирает лайк с записи (повторный вызов идемпотентен)."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._posts = posts
        self._likes = likes
        self._transaction_manager = transaction_manager

    async def execute(self, dto: UnlikePostDTO) -> PostUnlikeResultDTO:
        actor_id = await self._identity_provider.get_current_user_id()
        post = await self._posts.get_by_id(dto.post_id)
        if post is None:
            raise PostNotFoundError("Запись не найдена")

        await self._likes.remove(post.id, actor_id)
        counts = await self._likes.count_by_posts((post.id,))
        await self._transaction_manager.commit()
        return PostUnlikeResultDTO(
            post_id=post.id,
            likes_count=counts.get(post.id, 0),
            liked_by_me=False,
        )

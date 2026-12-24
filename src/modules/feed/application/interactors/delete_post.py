from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.feed.domain.exceptions import PostNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.feed.infrastructure.repositories import (
        PostCommentRepository,
        PostLikeRepository,
        PostRepository,
    )


@dataclass(frozen=True, slots=True)
class DeletePostDTO:
    post_id: UUID


class DeletePostInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        comments: PostCommentRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._posts = posts
        self._likes = likes
        self._comments = comments
        self._transaction_manager = transaction_manager

    async def execute(self, dto: DeletePostDTO) -> None:
        actor_id = await self._identity_provider.get_current_user_id()
        post = await self._posts.get_by_id(dto.post_id)
        if post is None:
            raise PostNotFoundError("Запись не найдена")

        post.ensure_can_be_deleted_by(actor_id)
        await self._likes.delete_by_post(post.id)
        await self._comments.delete_by_post(post.id)
        await self._posts.delete(post.id)
        await self._transaction_manager.commit()

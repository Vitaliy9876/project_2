from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.feed.domain.exceptions import PostNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.feed.infrastructure.repositories import (
        PostCommentRepository,
        PostRepository,
    )


@dataclass(frozen=True, slots=True)
class ListCommentsDTO:
    post_id: UUID


@dataclass(frozen=True, slots=True)
class CommentDTO:
    comment_id: UUID
    post_id: UUID
    author_id: UUID
    author_display_name: str
    author_identity_type: str
    author_avatar_url: str | None
    text: str
    created_at: datetime


class ListCommentsInteractor:
    """Комментарии к записи в хронологическом порядке."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        comments: PostCommentRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._posts = posts
        self._comments = comments
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: ListCommentsDTO) -> list[CommentDTO]:
        await self._identity_provider.get_current_user_id()
        post = await self._posts.get_by_id(dto.post_id)
        if post is None:
            raise PostNotFoundError("Запись не найдена")

        comments = await self._comments.list_by_post(post.id)
        summaries = await self._auth_facade.get_user_summaries(
            tuple(dict.fromkeys(comment.author_id for comment in comments))
        )
        items: list[CommentDTO] = []
        for comment in comments:
            author = summaries.get(comment.author_id)
            items.append(
                CommentDTO(
                    comment_id=comment.id,
                    post_id=comment.post_id,
                    author_id=comment.author_id,
                    author_display_name=(
                        author.display_name if author is not None else "Пользователь"
                    ),
                    author_identity_type=(
                        author.identity_type if author is not None else "unknown"
                    ),
                    author_avatar_url=author.avatar_url if author is not None else None,
                    text=comment.text,
                    created_at=comment.created_at,
                )
            )
        return items

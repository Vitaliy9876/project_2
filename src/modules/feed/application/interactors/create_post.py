from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.feed.domain.entities import Post

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.presentation.facade import AuthFacade
    from modules.feed.infrastructure.repositories import PostRepository


@dataclass(frozen=True, slots=True)
class CreatePostDTO:
    text: str


@dataclass(frozen=True, slots=True)
class CreatedPostDTO:
    post_id: UUID
    author_id: UUID
    author_display_name: str
    author_identity_type: str
    author_avatar_url: str | None
    text: str
    created_at: datetime


class CreatePostInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._posts = posts
        self._auth_facade = auth_facade
        self._transaction_manager = transaction_manager

    async def execute(self, dto: CreatePostDTO) -> CreatedPostDTO:
        author_id = await self._identity_provider.get_current_user_id()
        post = Post.create(author_id=author_id, text=dto.text)
        await self._posts.add(post)

        summaries = await self._auth_facade.get_user_summaries((author_id,))
        summary = summaries.get(author_id)

        await self._transaction_manager.commit()
        return CreatedPostDTO(
            post_id=post.id,
            author_id=author_id,
            author_display_name=summary.display_name if summary else "Пользователь",
            author_identity_type=summary.identity_type if summary else "unknown",
            author_avatar_url=summary.avatar_url if summary else None,
            text=post.text,
            created_at=post.created_at,
        )

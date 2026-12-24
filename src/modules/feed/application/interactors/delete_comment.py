from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.feed.domain.exceptions import CommentNotFoundError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.feed.infrastructure.repositories import PostCommentRepository


@dataclass(frozen=True, slots=True)
class DeleteCommentDTO:
    post_id: UUID
    comment_id: UUID


class DeleteCommentInteractor:
    """Удаляет комментарий, если его удаляет автор."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        comments: PostCommentRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._comments = comments
        self._transaction_manager = transaction_manager

    async def execute(self, dto: DeleteCommentDTO) -> None:
        actor_id = await self._identity_provider.get_current_user_id()
        comment = await self._comments.get_by_id(dto.comment_id)
        if comment is None or comment.post_id != dto.post_id:
            raise CommentNotFoundError("Комментарий не найден")

        comment.ensure_can_be_deleted_by(actor_id)
        await self._comments.delete(comment.id)
        await self._transaction_manager.commit()

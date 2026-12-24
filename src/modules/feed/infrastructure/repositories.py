from abc import ABC, abstractmethod
from collections.abc import Collection, Mapping
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncConnection

from modules.feed.domain.entities import Post, PostComment, PostLike
from modules.feed.infrastructure.tables import (
    POST_COMMENTS_TABLE,
    POST_LIKES_TABLE,
    POSTS_TABLE,
)

# ---------------------------------------------------------------------------
# Интерфейс репозитория и его SQLAlchemy-реализация лежат в одном файле.
# ---------------------------------------------------------------------------


class PostRepository(ABC):
    @abstractmethod
    async def add(self, post: Post) -> None: ...

    @abstractmethod
    async def get_by_id(self, post_id: UUID) -> Post | None: ...

    @abstractmethod
    async def list_latest(
        self,
        *,
        limit: int,
        author_ids: Collection[UUID] | None = None,
    ) -> list[Post]: ...

    @abstractmethod
    async def delete(self, post_id: UUID) -> None: ...


def _as_utc(value: datetime) -> datetime:
    """PostgreSQL возвращает aware datetime, SQLite в тестах — naive."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _restore_post(row: Mapping) -> Post:
    post = object.__new__(Post)
    post._id = row["id"]
    post._author_id = row["author_id"]
    post._text = row["text"]
    post._created_at = _as_utc(row["created_at"])
    return post


class SqlAlchemyPostRepository(PostRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, post: Post) -> None:
        await self._connection.execute(
            insert(POSTS_TABLE).values(
                id=post.id,
                author_id=post.author_id,
                text=post.text,
                created_at=post.created_at,
            )
        )

    async def get_by_id(self, post_id: UUID) -> Post | None:
        result = await self._connection.execute(
            select(POSTS_TABLE).where(POSTS_TABLE.c.id == post_id)
        )
        row = result.mappings().one_or_none()
        return _restore_post(row) if row is not None else None

    async def list_latest(
        self,
        *,
        limit: int,
        author_ids: Collection[UUID] | None = None,
    ) -> list[Post]:
        if author_ids is not None and not author_ids:
            return []
        statement = select(POSTS_TABLE)
        if author_ids is not None:
            statement = statement.where(POSTS_TABLE.c.author_id.in_(list(author_ids)))
        statement = statement.order_by(
            POSTS_TABLE.c.created_at.desc(),
            POSTS_TABLE.c.id.desc(),
        ).limit(limit)
        result = await self._connection.execute(statement)
        return [_restore_post(row) for row in result.mappings().all()]

    async def delete(self, post_id: UUID) -> None:
        await self._connection.execute(delete(POSTS_TABLE).where(POSTS_TABLE.c.id == post_id))


class PostLikeRepository(ABC):
    @abstractmethod
    async def add(self, like: PostLike) -> None: ...

    @abstractmethod
    async def exists(self, post_id: UUID, user_id: UUID) -> bool: ...

    @abstractmethod
    async def remove(self, post_id: UUID, user_id: UUID) -> None: ...

    @abstractmethod
    async def delete_by_post(self, post_id: UUID) -> None: ...

    @abstractmethod
    async def count_by_posts(self, post_ids: Collection[UUID]) -> dict[UUID, int]: ...

    @abstractmethod
    async def liked_post_ids(self, user_id: UUID, post_ids: Collection[UUID]) -> set[UUID]: ...


class PostCommentRepository(ABC):
    @abstractmethod
    async def add(self, comment: PostComment) -> None: ...

    @abstractmethod
    async def get_by_id(self, comment_id: UUID) -> PostComment | None: ...

    @abstractmethod
    async def list_by_post(self, post_id: UUID) -> list[PostComment]: ...

    @abstractmethod
    async def delete(self, comment_id: UUID) -> None: ...

    @abstractmethod
    async def delete_by_post(self, post_id: UUID) -> None: ...

    @abstractmethod
    async def count_by_posts(self, post_ids: Collection[UUID]) -> dict[UUID, int]: ...


def _restore_comment(row: Mapping) -> PostComment:
    comment = object.__new__(PostComment)
    comment._id = row["id"]
    comment._post_id = row["post_id"]
    comment._author_id = row["author_id"]
    comment._text = row["text"]
    comment._created_at = _as_utc(row["created_at"])
    return comment


class SqlAlchemyPostLikeRepository(PostLikeRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, like: PostLike) -> None:
        await self._connection.execute(
            insert(POST_LIKES_TABLE).values(
                post_id=like.post_id,
                user_id=like.user_id,
                created_at=like.created_at,
            )
        )

    async def exists(self, post_id: UUID, user_id: UUID) -> bool:
        result = await self._connection.execute(
            select(POST_LIKES_TABLE.c.post_id)
            .where(
                POST_LIKES_TABLE.c.post_id == post_id,
                POST_LIKES_TABLE.c.user_id == user_id,
            )
            .limit(1)
        )
        return result.first() is not None

    async def remove(self, post_id: UUID, user_id: UUID) -> None:
        await self._connection.execute(
            delete(POST_LIKES_TABLE).where(
                POST_LIKES_TABLE.c.post_id == post_id,
                POST_LIKES_TABLE.c.user_id == user_id,
            )
        )

    async def delete_by_post(self, post_id: UUID) -> None:
        await self._connection.execute(
            delete(POST_LIKES_TABLE).where(POST_LIKES_TABLE.c.post_id == post_id)
        )

    async def count_by_posts(self, post_ids: Collection[UUID]) -> dict[UUID, int]:
        unique_ids = tuple(dict.fromkeys(post_ids))
        if not unique_ids:
            return {}
        result = await self._connection.execute(
            select(POST_LIKES_TABLE.c.post_id, func.count())
            .where(POST_LIKES_TABLE.c.post_id.in_(unique_ids))
            .group_by(POST_LIKES_TABLE.c.post_id)
        )
        return {row[0]: int(row[1]) for row in result.all()}

    async def liked_post_ids(self, user_id: UUID, post_ids: Collection[UUID]) -> set[UUID]:
        unique_ids = tuple(dict.fromkeys(post_ids))
        if not unique_ids:
            return set()
        result = await self._connection.execute(
            select(POST_LIKES_TABLE.c.post_id).where(
                POST_LIKES_TABLE.c.user_id == user_id,
                POST_LIKES_TABLE.c.post_id.in_(unique_ids),
            )
        )
        return {row[0] for row in result.all()}


class SqlAlchemyPostCommentRepository(PostCommentRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, comment: PostComment) -> None:
        await self._connection.execute(
            insert(POST_COMMENTS_TABLE).values(
                id=comment.id,
                post_id=comment.post_id,
                author_id=comment.author_id,
                text=comment.text,
                created_at=comment.created_at,
            )
        )

    async def get_by_id(self, comment_id: UUID) -> PostComment | None:
        result = await self._connection.execute(
            select(POST_COMMENTS_TABLE).where(POST_COMMENTS_TABLE.c.id == comment_id)
        )
        row = result.mappings().one_or_none()
        return _restore_comment(row) if row is not None else None

    async def list_by_post(self, post_id: UUID) -> list[PostComment]:
        result = await self._connection.execute(
            select(POST_COMMENTS_TABLE)
            .where(POST_COMMENTS_TABLE.c.post_id == post_id)
            .order_by(
                POST_COMMENTS_TABLE.c.created_at.asc(),
                POST_COMMENTS_TABLE.c.id.asc(),
            )
        )
        return [_restore_comment(row) for row in result.mappings().all()]

    async def delete(self, comment_id: UUID) -> None:
        await self._connection.execute(
            delete(POST_COMMENTS_TABLE).where(POST_COMMENTS_TABLE.c.id == comment_id)
        )

    async def delete_by_post(self, post_id: UUID) -> None:
        await self._connection.execute(
            delete(POST_COMMENTS_TABLE).where(POST_COMMENTS_TABLE.c.post_id == post_id)
        )

    async def count_by_posts(self, post_ids: Collection[UUID]) -> dict[UUID, int]:
        unique_ids = tuple(dict.fromkeys(post_ids))
        if not unique_ids:
            return {}
        result = await self._connection.execute(
            select(POST_COMMENTS_TABLE.c.post_id, func.count())
            .where(POST_COMMENTS_TABLE.c.post_id.in_(unique_ids))
            .group_by(POST_COMMENTS_TABLE.c.post_id)
        )
        return {row[0]: int(row[1]) for row in result.all()}

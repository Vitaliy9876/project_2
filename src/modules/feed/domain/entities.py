from datetime import UTC, datetime
from uuid import UUID, uuid4

from modules.feed.domain.exceptions import (
    CommentAccessDeniedError,
    InvalidCommentTextError,
    InvalidPostTextError,
    PostAccessDeniedError,
)

POST_TEXT_MAX_LENGTH = 1000
COMMENT_TEXT_MAX_LENGTH = 1000


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Post:
    """Запись в ленте: автор, текст и время публикации.

    Экземпляр создаётся только через ``Post.create``; инфраструктура
    восстанавливает объект из БД напрямую.
    """

    _id: UUID
    _author_id: UUID
    _text: str
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        author_id: UUID,
        text: str,
        now: datetime | None = None,
    ) -> "Post":
        normalized_text = text.strip()
        if not normalized_text or len(normalized_text) > POST_TEXT_MAX_LENGTH:
            raise InvalidPostTextError(
                f"Текст записи должен содержать от 1 до {POST_TEXT_MAX_LENGTH} символов"
            )

        post = object.__new__(cls)
        post._id = uuid4()
        post._author_id = author_id
        post._text = normalized_text
        post._created_at = now or _utc_now()
        return post

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def author_id(self) -> UUID:
        return self._author_id

    @property
    def text(self) -> str:
        return self._text

    @property
    def created_at(self) -> datetime:
        return self._created_at

    def ensure_can_be_deleted_by(self, actor_id: UUID) -> None:
        if actor_id != self._author_id:
            raise PostAccessDeniedError("Удалить запись может только её автор")


class PostLike:
    """Лайк пользователя под записью (уникален по паре запись + пользователь)."""

    _post_id: UUID
    _user_id: UUID
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        post_id: UUID,
        user_id: UUID,
        now: datetime | None = None,
    ) -> "PostLike":
        like = object.__new__(cls)
        like._post_id = post_id
        like._user_id = user_id
        like._created_at = now or _utc_now()
        return like

    @property
    def post_id(self) -> UUID:
        return self._post_id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def created_at(self) -> datetime:
        return self._created_at


class PostComment:
    """Комментарий к записи в ленте."""

    _id: UUID
    _post_id: UUID
    _author_id: UUID
    _text: str
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        post_id: UUID,
        author_id: UUID,
        text: str,
        now: datetime | None = None,
    ) -> "PostComment":
        normalized_text = text.strip()
        if not normalized_text or len(normalized_text) > COMMENT_TEXT_MAX_LENGTH:
            raise InvalidCommentTextError(
                f"Комментарий должен содержать от 1 до {COMMENT_TEXT_MAX_LENGTH} символов"
            )

        comment = object.__new__(cls)
        comment._id = uuid4()
        comment._post_id = post_id
        comment._author_id = author_id
        comment._text = normalized_text
        comment._created_at = now or _utc_now()
        return comment

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def post_id(self) -> UUID:
        return self._post_id

    @property
    def author_id(self) -> UUID:
        return self._author_id

    @property
    def text(self) -> str:
        return self._text

    @property
    def created_at(self) -> datetime:
        return self._created_at

    def ensure_can_be_deleted_by(self, actor_id: UUID) -> None:
        if actor_id != self._author_id:
            raise CommentAccessDeniedError("Удалить комментарий может только его автор")

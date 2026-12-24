class FeedError(Exception):
    """Базовое исключение домена ленты."""


class InvalidPostTextError(FeedError):
    """Текст записи пустой или слишком длинный."""


class PostNotFoundError(FeedError):
    """Запись не найдена."""


class PostAccessDeniedError(FeedError):
    """У текущего пользователя нет прав на действие с записью."""


class InvalidCommentTextError(FeedError):
    """Текст комментария пустой или слишком длинный."""


class CommentNotFoundError(FeedError):
    """Комментарий не найден."""


class CommentAccessDeniedError(FeedError):
    """У текущего пользователя нет прав на действие с комментарием."""

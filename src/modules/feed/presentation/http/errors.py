from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from modules.feed.domain.exceptions import (
    CommentAccessDeniedError,
    CommentNotFoundError,
    FeedError,
    InvalidCommentTextError,
    InvalidPostTextError,
    PostAccessDeniedError,
    PostNotFoundError,
)

# Порядок важен: более специфичные исключения проверяются раньше базовых.
_ERROR_STATUS: tuple[tuple[type[Exception], int], ...] = (
    (InvalidPostTextError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (InvalidCommentTextError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (PostNotFoundError, status.HTTP_404_NOT_FOUND),
    (CommentNotFoundError, status.HTTP_404_NOT_FOUND),
    (CommentAccessDeniedError, status.HTTP_403_FORBIDDEN),
    (PostAccessDeniedError, status.HTTP_403_FORBIDDEN),
)


def _status_for(error: Exception) -> int:
    for error_type, status_code in _ERROR_STATUS:
        if isinstance(error, error_type):
            return status_code
    return status.HTTP_400_BAD_REQUEST


async def feed_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=_status_for(exc),
        content={"detail": str(exc)},
    )


def register_feed_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(FeedError, feed_error_handler)

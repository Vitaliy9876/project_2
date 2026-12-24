from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from modules.friends.domain.exceptions import (
    AlreadyFriendsError,
    CannotAddSelfError,
    FriendRequestAlreadyExistsError,
    FriendsError,
    FriendshipAccessDeniedError,
    FriendshipNotFoundError,
    FriendshipStateError,
    UserNotFoundError,
)

# Порядок важен: более специфичные исключения проверяются раньше базовых.
_ERROR_STATUS: tuple[tuple[type[Exception], int], ...] = (
    (CannotAddSelfError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (UserNotFoundError, status.HTTP_404_NOT_FOUND),
    (FriendshipNotFoundError, status.HTTP_404_NOT_FOUND),
    (FriendshipAccessDeniedError, status.HTTP_403_FORBIDDEN),
    (AlreadyFriendsError, status.HTTP_409_CONFLICT),
    (FriendRequestAlreadyExistsError, status.HTTP_409_CONFLICT),
    (FriendshipStateError, status.HTTP_409_CONFLICT),
)


def _status_for(error: Exception) -> int:
    for error_type, status_code in _ERROR_STATUS:
        if isinstance(error, error_type):
            return status_code
    return status.HTTP_400_BAD_REQUEST


async def friends_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=_status_for(exc),
        content={"detail": str(exc)},
    )


def register_friends_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(FriendsError, friends_error_handler)

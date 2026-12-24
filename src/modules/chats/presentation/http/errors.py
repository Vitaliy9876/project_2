from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from modules.chats.domain.exceptions import (
    CannotChatWithSelfError,
    ChatAccessDeniedError,
    ChatNotFoundError,
    ChatParticipantNotFoundError,
    ChatsError,
    DirectChatAlreadyExistsError,
    InvalidChatTitleError,
    InvalidGroupMembersError,
    InvalidMessageTextError,
)

# Порядок важен: более специфичные исключения проверяются раньше базовых.
_ERROR_STATUS: tuple[tuple[type[Exception], int], ...] = (
    (CannotChatWithSelfError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (InvalidChatTitleError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (InvalidGroupMembersError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (InvalidMessageTextError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (ChatParticipantNotFoundError, status.HTTP_404_NOT_FOUND),
    (ChatNotFoundError, status.HTTP_404_NOT_FOUND),
    (ChatAccessDeniedError, status.HTTP_403_FORBIDDEN),
    (DirectChatAlreadyExistsError, status.HTTP_409_CONFLICT),
)


def _status_for(error: Exception) -> int:
    for error_type, status_code in _ERROR_STATUS:
        if isinstance(error, error_type):
            return status_code
    return status.HTTP_400_BAD_REQUEST


async def chats_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=_status_for(exc),
        content={"detail": str(exc)},
    )


def register_chats_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ChatsError, chats_error_handler)

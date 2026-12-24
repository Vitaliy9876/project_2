from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from modules.auth.application.errors import InvalidSearchQueryError, WeakPasswordError
from modules.auth.domain.exceptions import (
    AuthError,
    AuthValidationError,
    IdentityAlreadyExistsError,
    InvalidCredentialsError,
    UnauthorizedError,
    UserBlockedError,
    UserNotFoundError,
)

# Порядок важен: более специфичные исключения проверяются раньше базовых.
_ERROR_STATUS: tuple[tuple[type[Exception], int], ...] = (
    (IdentityAlreadyExistsError, status.HTTP_409_CONFLICT),
    (UserBlockedError, status.HTTP_403_FORBIDDEN),
    (InvalidCredentialsError, status.HTTP_401_UNAUTHORIZED),
    (UnauthorizedError, status.HTTP_401_UNAUTHORIZED),
    (UserNotFoundError, status.HTTP_404_NOT_FOUND),
    (WeakPasswordError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (InvalidSearchQueryError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (AuthValidationError, status.HTTP_422_UNPROCESSABLE_CONTENT),
)


def _status_for(error: Exception) -> int:
    for error_type, status_code in _ERROR_STATUS:
        if isinstance(error, error_type):
            return status_code
    return status.HTTP_400_BAD_REQUEST


async def auth_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=_status_for(exc),
        content={"detail": str(exc)},
    )


def register_auth_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, auth_error_handler)
    app.add_exception_handler(WeakPasswordError, auth_error_handler)
    app.add_exception_handler(InvalidSearchQueryError, auth_error_handler)

from fastapi import Request

from core.identity_provider import SessionTokenGetter

TOKEN_MAX_LENGTH = 512


class HTTPBearerTokenGetter(SessionTokenGetter):
    """Достаёт bearer-токен из заголовка ``Authorization`` HTTP-запроса."""

    def __init__(self, request: Request) -> None:
        self._request = request

    async def get(self) -> str | None:
        authorization = self._request.headers.get("Authorization")

        if authorization is None:
            return None

        scheme, _, value = authorization.partition(" ")

        if scheme.lower() != "bearer":
            return None

        token = value.strip()
        if not token or len(token) > TOKEN_MAX_LENGTH:
            return None

        return token

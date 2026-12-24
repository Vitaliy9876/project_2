import pytest
from starlette.requests import Request

from modules.auth.presentation.http.token_getter import HTTPBearerTokenGetter


def _request(authorization: str | None) -> Request:
    headers = []
    if authorization is not None:
        headers.append((b"authorization", authorization.encode("latin-1")))
    return Request({"type": "http", "headers": headers})


@pytest.mark.anyio
async def test_http_bearer_token_getter_extracts_token() -> None:
    getter = HTTPBearerTokenGetter(_request("Bearer abc.def"))
    assert await getter.get() == "abc.def"


@pytest.mark.anyio
async def test_http_bearer_token_getter_rejects_missing_or_invalid_header() -> None:
    for header in (None, "", "Basic abc", "Bearer", "Bearer   ", "Bearer " + "x" * 513):
        getter = HTTPBearerTokenGetter(_request(header))
        assert await getter.get() is None

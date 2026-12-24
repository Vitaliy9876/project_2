from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from core.identity_provider import SessionTokenGetter
from modules.auth.application.interactors.register import RegisterDTO
from modules.auth.domain.entities import Session, User
from modules.auth.domain.exceptions import SessionExpiredError, UnauthorizedError
from modules.auth.domain.value_objects import UserStatus
from modules.auth.infrastructure.identity_provider import HTTPIdentityProvider
from modules.auth.infrastructure.security import hash_session_token
from tests.auth.fakes import AuthFakes


class FakeSessionTokenGetter(SessionTokenGetter):
    def __init__(self, token: str | None) -> None:
        self._token = token

    async def get(self) -> str | None:
        return self._token


async def _setup(fakes: AuthFakes, *, user: User | None = None) -> tuple[User, str, Session]:
    if user is None:
        await fakes.register_interactor().execute(
            RegisterDTO("email", "student@example.com", "secret-password")
        )
        user = next(iter(fakes.store.users.values()))

    token, token_hash = fakes.tokens.generate()
    session = Session.create(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    await fakes.sessions.add(session)
    return user, token, session


@pytest.mark.anyio
async def test_http_identity_provider_returns_user_and_session_ids() -> None:
    fakes = AuthFakes()
    user, token, session = await _setup(fakes)

    provider = HTTPIdentityProvider(
        session_token_getter=FakeSessionTokenGetter(token),
        session_repository=fakes.sessions,
        user_repository=fakes.users,
    )

    assert await provider.get_current_user_id() == user.id
    assert await provider.get_current_session_id() == session.id


@pytest.mark.anyio
async def test_http_identity_provider_rejects_missing_and_unknown_tokens() -> None:
    fakes = AuthFakes()
    await _setup(fakes)

    for token in (None, "unknown-token"):
        provider = HTTPIdentityProvider(
            session_token_getter=FakeSessionTokenGetter(token),
            session_repository=fakes.sessions,
            user_repository=fakes.users,
        )
        with pytest.raises(UnauthorizedError):
            await provider.get_current_user_id()


@pytest.mark.anyio
async def test_http_identity_provider_rejects_expired_session() -> None:
    fakes = AuthFakes()
    user, token, _ = await _setup(fakes)
    fakes.store.sessions.clear()
    await fakes.sessions.add(
        Session.create(
            user_id=user.id,
            token_hash=hash_session_token(token),
            expires_at=datetime.now(UTC) - timedelta(seconds=1),
        )
    )

    provider = HTTPIdentityProvider(
        session_token_getter=FakeSessionTokenGetter(token),
        session_repository=fakes.sessions,
        user_repository=fakes.users,
    )

    with pytest.raises(SessionExpiredError):
        await provider.get_current_session_id()


@pytest.mark.anyio
async def test_http_identity_provider_rejects_blocked_or_missing_user() -> None:
    fakes = AuthFakes()
    blocked_user = User.create(status=UserStatus.BLOCKED)
    await fakes.users.add(blocked_user)
    token, token_hash = fakes.tokens.generate()
    await fakes.sessions.add(
        Session.create(
            user_id=blocked_user.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )

    provider = HTTPIdentityProvider(
        session_token_getter=FakeSessionTokenGetter(token),
        session_repository=fakes.sessions,
        user_repository=fakes.users,
    )
    with pytest.raises(UnauthorizedError):
        await provider.get_current_user_id()

    missing_user_id = uuid4()
    missing_token, missing_hash = fakes.tokens.generate()
    await fakes.sessions.add(
        Session.create(
            user_id=missing_user_id,
            token_hash=missing_hash,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    provider = HTTPIdentityProvider(
        session_token_getter=FakeSessionTokenGetter(missing_token),
        session_repository=fakes.sessions,
        user_repository=fakes.users,
    )
    with pytest.raises(UnauthorizedError):
        await provider.get_current_user_id()

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from modules.auth.application.errors import WeakPasswordError
from modules.auth.application.interactors.authenticate_session import AuthenticateSessionDTO
from modules.auth.application.interactors.get_current_user import GetCurrentUserDTO
from modules.auth.application.interactors.login import LoginDTO
from modules.auth.application.interactors.logout import LogoutDTO
from modules.auth.application.interactors.register import RegisterDTO
from modules.auth.domain.entities import Credential, Identity, Session, User
from modules.auth.domain.exceptions import (
    IdentityAlreadyExistsError,
    InvalidCredentialsError,
    InvalidIdentifierError,
    SessionExpiredError,
    UnauthorizedError,
    UserBlockedError,
)
from modules.auth.domain.value_objects import CredentialType, IdentityType, UserStatus
from tests.auth.fakes import AuthFakes, FakeIdentityProvider


@pytest.mark.anyio
async def test_register_creates_user_identity_credential_and_commits() -> None:
    fakes = AuthFakes()

    result = await fakes.register_interactor().execute(
        RegisterDTO(
            identity_type="email",
            identifier=" Student@Example.COM ",
            password="secret-password",
        )
    )

    assert result.status == "active"
    assert result.identity_type == "email"
    assert result.identifier == "student@example.com"
    assert len(fakes.store.users) == 1
    assert len(fakes.store.identities) == 1
    assert len(fakes.store.credentials) == 1
    assert fakes.store.commits == 1

    credential = next(iter(fakes.store.credentials.values()))
    assert credential.secret == "hashed::secret-password"
    assert credential.secret != "secret-password"
    assert credential.credential_type is CredentialType.PASSWORD


@pytest.mark.anyio
async def test_register_rejects_duplicate_identifier_ignoring_case() -> None:
    fakes = AuthFakes()
    interactor = fakes.register_interactor()
    await interactor.execute(RegisterDTO("email", "student@example.com", "secret-password"))

    with pytest.raises(IdentityAlreadyExistsError):
        await interactor.execute(RegisterDTO("email", "STUDENT@example.com", "another-password"))

    assert len(fakes.store.users) == 1
    assert fakes.store.commits == 1


@pytest.mark.anyio
async def test_register_validates_password_and_identifier() -> None:
    fakes = AuthFakes()
    interactor = fakes.register_interactor()

    with pytest.raises(WeakPasswordError):
        await interactor.execute(RegisterDTO("email", "student@example.com", "short"))

    with pytest.raises(InvalidIdentifierError):
        await interactor.execute(RegisterDTO("email", "not-an-email", "secret-password"))

    assert fakes.store.users == {}
    assert fakes.store.commits == 0


@pytest.mark.anyio
async def test_login_creates_hashed_session_and_commits() -> None:
    fakes = AuthFakes()
    await fakes.register_interactor().execute(
        RegisterDTO("phone", "8 (999) 123-45-67", "secret-password")
    )

    result = await fakes.login_interactor().execute(
        LoginDTO(identifier="+7 999 123-45-67", password="secret-password")
    )

    assert result.user.id == next(iter(fakes.store.users))
    assert result.user.status == "active"
    assert result.session_token == "raw-session-token-1"
    assert result.expires_at > datetime.now(UTC)
    assert len(fakes.store.sessions) == 1

    session = next(iter(fakes.store.sessions.values()))
    assert session.token_hash == fakes.tokens.hash(result.session_token)
    assert session.token_hash != result.session_token
    assert fakes.store.commits == 2


@pytest.mark.anyio
async def test_login_rejects_wrong_credentials_without_session() -> None:
    fakes = AuthFakes()
    await fakes.register_interactor().execute(
        RegisterDTO("username", "student_2026", "secret-password")
    )
    interactor = fakes.login_interactor()

    with pytest.raises(InvalidCredentialsError):
        await interactor.execute(LoginDTO("student_2026", "wrong-password"))

    with pytest.raises(InvalidCredentialsError):
        await interactor.execute(LoginDTO("unknown_user", "secret-password"))

    with pytest.raises(InvalidCredentialsError):
        await interactor.execute(LoginDTO("not an identifier @", "secret-password"))

    assert fakes.store.sessions == {}
    assert fakes.store.commits == 1


@pytest.mark.anyio
async def test_login_rejects_blocked_user() -> None:
    fakes = AuthFakes()
    user = User.create(status=UserStatus.BLOCKED)
    identity = Identity.create(
        user_id=user.id,
        identity_type=IdentityType.EMAIL,
        identifier="blocked@example.com",
    )
    credential = Credential.create(
        user_id=user.id,
        credential_type=CredentialType.PASSWORD,
        secret=fakes.hasher.hash("secret-password"),
    )
    await fakes.users.add(user)
    await fakes.identities.add(identity)
    await fakes.credentials.add(credential)

    with pytest.raises(UserBlockedError):
        await fakes.login_interactor().execute(LoginDTO("blocked@example.com", "secret-password"))

    assert fakes.store.sessions == {}


@pytest.mark.anyio
async def test_authenticate_session_checks_expiration_and_user() -> None:
    fakes = AuthFakes()
    registered = await fakes.register_interactor().execute(
        RegisterDTO("email", "student@example.com", "secret-password")
    )
    token, token_hash = fakes.tokens.generate()

    expired = Session.create(
        user_id=registered.user_id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) - timedelta(seconds=1),
    )
    await fakes.sessions.add(expired)

    with pytest.raises(SessionExpiredError):
        await fakes.authenticate_session_interactor().execute(
            AuthenticateSessionDTO(session_token=token)
        )

    valid_token, valid_hash = fakes.tokens.generate()
    valid = Session.create(
        user_id=registered.user_id,
        token_hash=valid_hash,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    await fakes.sessions.add(valid)

    result = await fakes.authenticate_session_interactor().execute(
        AuthenticateSessionDTO(session_token=valid_token)
    )
    assert result.user_id == registered.user_id
    assert result.session_id == valid.id
    assert result.status == "active"

    with pytest.raises(UnauthorizedError):
        await fakes.authenticate_session_interactor().execute(
            AuthenticateSessionDTO(session_token="unknown-token")
        )


@pytest.mark.anyio
async def test_get_current_user_uses_identity_provider() -> None:
    fakes = AuthFakes()
    registered = await fakes.register_interactor().execute(
        RegisterDTO("username", "Student_2026", "secret-password")
    )
    provider = FakeIdentityProvider.for_user(registered.user_id, uuid4())

    result = await fakes.get_current_user_interactor(provider).execute(GetCurrentUserDTO())

    assert result.user_id == registered.user_id
    assert result.status == "active"
    assert [(item.identity_type, item.identifier) for item in result.identities] == [
        ("username", "student_2026")
    ]

    with pytest.raises(UnauthorizedError):
        await fakes.get_current_user_interactor(FakeIdentityProvider()).execute(GetCurrentUserDTO())


@pytest.mark.anyio
async def test_logout_deletes_only_current_session_and_commits() -> None:
    fakes = AuthFakes()
    registered = await fakes.register_interactor().execute(
        RegisterDTO("email", "student@example.com", "secret-password")
    )
    first_login = await fakes.login_interactor().execute(
        LoginDTO("student@example.com", "secret-password")
    )
    second_login = await fakes.login_interactor().execute(
        LoginDTO("student@example.com", "secret-password")
    )
    assert len(fakes.store.sessions) == 2

    first_session = next(
        session
        for session in fakes.store.sessions.values()
        if session.token_hash == fakes.tokens.hash(first_login.session_token)
    )
    provider = FakeIdentityProvider.for_user(registered.user_id, first_session.id)

    await fakes.logout_interactor(provider).execute(LogoutDTO())

    remaining = next(iter(fakes.store.sessions.values()))
    assert remaining.token_hash == fakes.tokens.hash(second_login.session_token)
    assert fakes.store.commits == 4

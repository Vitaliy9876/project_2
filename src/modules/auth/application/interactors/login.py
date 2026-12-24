from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from modules.auth.domain.entities import Session
from modules.auth.domain.exceptions import (
    AuthValidationError,
    InvalidCredentialsError,
)
from modules.auth.domain.value_objects import (
    CredentialType,
    detect_identity_type,
    normalize_identifier,
)

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        CredentialRepository,
        IdentityRepository,
        SessionRepository,
        UserRepository,
    )
    from modules.auth.infrastructure.security import (
        PasswordHasher,
        SessionTokenService,
    )


@dataclass(frozen=True, slots=True)
class LoginDTO:
    identifier: str
    password: str


@dataclass(frozen=True, slots=True)
class LoginUserDTO:
    id: UUID
    status: str
    created_at: datetime
    display_name: str | None
    avatar_url: str | None


@dataclass(frozen=True, slots=True)
class LoginResultDTO:
    session_token: str
    expires_at: datetime
    user: LoginUserDTO


class LoginInteractor:
    def __init__(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        credentials: CredentialRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher,
        tokens: SessionTokenService,
        transaction_manager: TransactionManager,
        session_ttl: timedelta,
    ) -> None:
        self._users = users
        self._identities = identities
        self._credentials = credentials
        self._sessions = sessions
        self._hasher = hasher
        self._tokens = tokens
        self._transaction_manager = transaction_manager
        self._session_ttl = session_ttl

    async def execute(self, dto: LoginDTO) -> LoginResultDTO:
        if not dto.identifier.strip() or not dto.password:
            raise InvalidCredentialsError("Неверный идентификатор или пароль")

        try:
            identity_type = detect_identity_type(dto.identifier)
            identifier = normalize_identifier(identity_type, dto.identifier)
        except AuthValidationError as exc:
            # Не раскрываем, что именно неверно: идентификатор или пароль.
            raise InvalidCredentialsError("Неверный идентификатор или пароль") from exc

        identity = await self._identities.find_by_identifier(identity_type, identifier)
        if identity is None:
            raise InvalidCredentialsError("Неверный идентификатор или пароль")

        credential = await self._credentials.get_by_user_and_type(
            identity.user_id,
            CredentialType.PASSWORD,
        )
        if credential is None or not self._hasher.verify(dto.password, credential.secret):
            raise InvalidCredentialsError("Неверный идентификатор или пароль")

        user = await self._users.get_by_id(identity.user_id)
        if user is None:
            raise InvalidCredentialsError("Неверный идентификатор или пароль")
        user.ensure_can_authenticate()

        session_token, token_hash = self._tokens.generate()
        expires_at = datetime.now(UTC) + self._session_ttl
        session = Session.create(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        await self._sessions.add(session)
        await self._transaction_manager.commit()

        return LoginResultDTO(
            session_token=session_token,
            expires_at=session.expires_at,
            user=LoginUserDTO(
                id=user.id,
                status=user.status.value,
                created_at=user.created_at,
                display_name=user.display_name,
                avatar_url=user.avatar_url,
            ),
        )

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from modules.auth.application.errors import WeakPasswordError
from modules.auth.domain.entities import Credential, Identity, User
from modules.auth.domain.exceptions import IdentityAlreadyExistsError
from modules.auth.domain.value_objects import (
    CredentialType,
    normalize_identifier,
    parse_identity_type,
)

if TYPE_CHECKING:
    # Интерфейсы лежат рядом с реализациями в infrastructure и импортируются
    # только для типизации, чтобы приложение не зависело от инфраструктуры в runtime.
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        CredentialRepository,
        IdentityRepository,
        UserRepository,
    )
    from modules.auth.infrastructure.security import PasswordHasher

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


@dataclass(frozen=True, slots=True)
class RegisterDTO:
    identity_type: str
    identifier: str
    password: str
    display_name: str | None = None


@dataclass(frozen=True, slots=True)
class RegisterResultDTO:
    user_id: UUID
    status: str
    identity_type: str
    identifier: str


class RegisterInteractor:
    def __init__(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        credentials: CredentialRepository,
        hasher: PasswordHasher,
        transaction_manager: TransactionManager,
    ) -> None:
        self._users = users
        self._identities = identities
        self._credentials = credentials
        self._hasher = hasher
        self._transaction_manager = transaction_manager

    async def execute(self, dto: RegisterDTO) -> RegisterResultDTO:
        identity_type = parse_identity_type(dto.identity_type)
        identifier = normalize_identifier(identity_type, dto.identifier)
        self._ensure_password_is_valid(dto.password)

        if await self._identities.identifier_exists(identity_type, identifier):
            raise IdentityAlreadyExistsError("Этот идентификатор уже зарегистрирован")

        user = User.create(display_name=dto.display_name)
        identity = Identity.create(
            user_id=user.id,
            identity_type=identity_type,
            identifier=identifier,
        )
        credential = Credential.create(
            user_id=user.id,
            credential_type=CredentialType.PASSWORD,
            secret=self._hasher.hash(dto.password),
        )

        await self._users.add(user)
        await self._identities.add(identity)
        await self._credentials.add(credential)
        await self._transaction_manager.commit()

        return RegisterResultDTO(
            user_id=user.id,
            status=user.status.value,
            identity_type=identity.identity_type.value,
            identifier=identity.identifier,
        )

    @staticmethod
    def _ensure_password_is_valid(password: str) -> None:
        if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
            raise WeakPasswordError(
                f"Пароль должен содержать от {PASSWORD_MIN_LENGTH} "
                f"до {PASSWORD_MAX_LENGTH} символов"
            )

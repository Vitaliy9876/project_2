import hashlib
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.application.interactors.authenticate_session import (
    AuthenticateSessionInteractor,
)
from modules.auth.application.interactors.get_current_user import GetCurrentUserInteractor
from modules.auth.application.interactors.login import LoginInteractor
from modules.auth.application.interactors.logout import LogoutInteractor
from modules.auth.application.interactors.register import RegisterInteractor
from modules.auth.domain.entities import Credential, Identity, Session, User
from modules.auth.domain.exceptions import UnauthorizedError
from modules.auth.domain.value_objects import CredentialType, IdentityType


@dataclass
class FakeStore:
    users: dict[UUID, User] = field(default_factory=dict)
    identities: dict[UUID, Identity] = field(default_factory=dict)
    credentials: dict[UUID, Credential] = field(default_factory=dict)
    sessions: dict[UUID, Session] = field(default_factory=dict)
    commits: int = 0
    rollbacks: int = 0


class FakeUserRepository:
    def __init__(self, store: FakeStore) -> None:
        self._store = store

    async def add(self, user: User) -> None:
        self._store.users[user.id] = user

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._store.users.get(user_id)

    async def list_by_ids(self, user_ids: tuple[UUID, ...]) -> list[User]:
        return [user for user_id, user in self._store.users.items() if user_id in user_ids]

    async def update(self, user: User) -> None:
        self._store.users[user.id] = user

    async def search_by_display_name(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[User]:
        needle = query.casefold()
        matches = [
            user
            for user in self._store.users.values()
            if user.id != exclude_user_id
            and user.display_name
            and needle in user.display_name.casefold()
        ]
        return matches[:limit]


class FakeIdentityRepository:
    def __init__(self, store: FakeStore) -> None:
        self._store = store

    async def add(self, identity: Identity) -> None:
        self._store.identities[identity.id] = identity

    async def find_by_identifier(
        self, identity_type: IdentityType, identifier: str
    ) -> Identity | None:
        for identity in self._store.identities.values():
            if identity.identity_type == identity_type and identity.identifier == identifier:
                return identity
        return None

    async def identifier_exists(self, identity_type: IdentityType, identifier: str) -> bool:
        return (await self.find_by_identifier(identity_type, identifier)) is not None

    async def list_by_user_id(self, user_id: UUID) -> list[Identity]:
        return [
            identity for identity in self._store.identities.values() if identity.user_id == user_id
        ]

    async def list_by_user_ids(self, user_ids: tuple[UUID, ...]) -> list[Identity]:
        return [
            identity for identity in self._store.identities.values() if identity.user_id in user_ids
        ]

    async def search(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[Identity]:
        needle = query.casefold()
        return [
            identity
            for identity in self._store.identities.values()
            if identity.user_id != exclude_user_id and needle in identity.identifier.casefold()
        ][:limit]


class FakeCredentialRepository:
    def __init__(self, store: FakeStore) -> None:
        self._store = store

    async def add(self, credential: Credential) -> None:
        self._store.credentials[credential.id] = credential

    async def get_by_user_and_type(
        self, user_id: UUID, credential_type: CredentialType
    ) -> Credential | None:
        for credential in self._store.credentials.values():
            if credential.user_id == user_id and credential.credential_type == credential_type:
                return credential
        return None


class FakeSessionRepository:
    def __init__(self, store: FakeStore) -> None:
        self._store = store

    async def add(self, session: Session) -> None:
        self._store.sessions[session.id] = session

    async def get_by_token_hash(self, token_hash: str) -> Session | None:
        for session in self._store.sessions.values():
            if session.token_hash == token_hash:
                return session
        return None

    async def delete_by_id(self, session_id: UUID) -> None:
        self._store.sessions.pop(session_id, None)


class FakeTransactionManager:
    def __init__(self, store: FakeStore) -> None:
        self._store = store

    async def commit(self) -> None:
        self._store.commits += 1

    async def rollback(self) -> None:
        self._store.rollbacks += 1


class FakePasswordHasher:
    def hash(self, password: str) -> str:
        return f"hashed::{password}"

    def verify(self, password: str, password_hash: str) -> bool:
        return password_hash == self.hash(password)


class FakeSessionTokenService:
    def __init__(self) -> None:
        self._counter = 0

    def generate(self) -> tuple[str, str]:
        self._counter += 1
        token = f"raw-session-token-{self._counter}"
        return token, self.hash(token)

    def hash(self, token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass
class FakeIdentityProvider(IdentityProvider):
    user_id: UUID | None = None
    session_id: UUID | None = None

    @classmethod
    def for_user(cls, user_id: UUID, session_id: UUID) -> "FakeIdentityProvider":
        return cls(user_id=user_id, session_id=session_id)

    def _require_user_id(self) -> UUID:
        if self.user_id is None:
            raise UnauthorizedError("Требуется авторизация")
        return self.user_id

    def _require_session_id(self) -> UUID:
        if self.session_id is None:
            raise UnauthorizedError("Требуется авторизация")
        return self.session_id

    async def get_current_user_id(self) -> UUID:
        return self._require_user_id()

    async def get_current_session_id(self) -> UUID:
        return self._require_session_id()


@dataclass
class AuthFakes:
    store: FakeStore = field(default_factory=FakeStore)
    hasher: FakePasswordHasher = field(default_factory=FakePasswordHasher)
    tokens: FakeSessionTokenService = field(default_factory=FakeSessionTokenService)

    def __post_init__(self) -> None:
        self.users = FakeUserRepository(self.store)
        self.identities = FakeIdentityRepository(self.store)
        self.credentials = FakeCredentialRepository(self.store)
        self.sessions = FakeSessionRepository(self.store)
        self.transaction_manager = FakeTransactionManager(self.store)

    def register_interactor(self) -> RegisterInteractor:
        return RegisterInteractor(
            users=self.users,
            identities=self.identities,
            credentials=self.credentials,
            hasher=self.hasher,
            transaction_manager=self.transaction_manager,
        )

    def login_interactor(self, ttl: timedelta = timedelta(days=30)) -> LoginInteractor:
        return LoginInteractor(
            users=self.users,
            identities=self.identities,
            credentials=self.credentials,
            sessions=self.sessions,
            hasher=self.hasher,
            tokens=self.tokens,
            transaction_manager=self.transaction_manager,
            session_ttl=ttl,
        )

    def authenticate_session_interactor(self) -> AuthenticateSessionInteractor:
        return AuthenticateSessionInteractor(
            sessions=self.sessions,
            users=self.users,
            tokens=self.tokens,
            transaction_manager=self.transaction_manager,
        )

    def get_current_user_interactor(
        self, identity_provider: IdentityProvider
    ) -> GetCurrentUserInteractor:
        return GetCurrentUserInteractor(
            identity_provider=identity_provider,
            users=self.users,
            identities=self.identities,
            transaction_manager=self.transaction_manager,
        )

    def logout_interactor(self, identity_provider: IdentityProvider) -> LogoutInteractor:
        return LogoutInteractor(
            identity_provider=identity_provider,
            sessions=self.sessions,
            transaction_manager=self.transaction_manager,
        )

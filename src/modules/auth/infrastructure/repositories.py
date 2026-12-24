from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from modules.auth.domain.entities import Credential, Identity, Session, User
from modules.auth.domain.exceptions import IdentityAlreadyExistsError
from modules.auth.domain.value_objects import (
    CredentialType,
    IdentityType,
    UserStatus,
)
from modules.auth.infrastructure.tables import (
    CREDENTIAL_TABLE,
    IDENTITY_TABLE,
    SESSIONS_TABLE,
    USERS_TABLE,
)

# ---------------------------------------------------------------------------
# Интерфейсы репозиториев.
# Намеренно лежат в том же слое и файле, что и реализации ниже.
# ---------------------------------------------------------------------------


class UserRepository(ABC):
    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def list_by_ids(self, user_ids: Sequence[UUID]) -> list[User]: ...

    @abstractmethod
    async def update(self, user: User) -> None: ...

    @abstractmethod
    async def search_by_display_name(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[User]: ...


class IdentityRepository(ABC):
    @abstractmethod
    async def add(self, identity: Identity) -> None: ...

    @abstractmethod
    async def find_by_identifier(
        self, identity_type: IdentityType, identifier: str
    ) -> Identity | None: ...

    @abstractmethod
    async def identifier_exists(self, identity_type: IdentityType, identifier: str) -> bool: ...

    @abstractmethod
    async def list_by_user_id(self, user_id: UUID) -> list[Identity]: ...

    @abstractmethod
    async def list_by_user_ids(self, user_ids: Sequence[UUID]) -> list[Identity]: ...

    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[Identity]: ...


class CredentialRepository(ABC):
    @abstractmethod
    async def add(self, credential: Credential) -> None: ...

    @abstractmethod
    async def get_by_user_and_type(
        self, user_id: UUID, credential_type: CredentialType
    ) -> Credential | None: ...


class SessionRepository(ABC):
    @abstractmethod
    async def add(self, session: Session) -> None: ...

    @abstractmethod
    async def get_by_token_hash(self, token_hash: str) -> Session | None: ...

    @abstractmethod
    async def delete_by_id(self, session_id: UUID) -> None: ...


def _as_utc(value: datetime) -> datetime:
    """PostgreSQL возвращает aware datetime, SQLite в тестах — naive."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


# ---------------------------------------------------------------------------
# Ручное восстановление доменных объектов из строк БД.
# Важно: здесь намеренно НЕ вызывается classmethod create() — он предназначен
# только для создания новых сущностей. Приватные атрибуты заполняются напрямую.
# ---------------------------------------------------------------------------


def _restore_user(row: Mapping) -> User:
    user = object.__new__(User)
    user._id = row["id"]
    user._status = UserStatus(row["status"])
    user._created_at = _as_utc(row["created_at"])
    user._display_name = row["display_name"]
    user._avatar_url = row["avatar_url"]
    return user


def _restore_identity(row: Mapping) -> Identity:
    identity = object.__new__(Identity)
    identity._id = row["id"]
    identity._user_id = row["user_id"]
    identity._identity_type = IdentityType(row["type"])
    identity._identifier = row["identifier"]
    identity._created_at = _as_utc(row["created_at"])
    return identity


def _restore_credential(row: Mapping) -> Credential:
    credential = object.__new__(Credential)
    credential._id = row["id"]
    credential._user_id = row["user_id"]
    credential._credential_type = CredentialType(row["type"])
    credential._secret = row["secret"]
    credential._created_at = _as_utc(row["created_at"])
    return credential


def _restore_session(row: Mapping) -> Session:
    session = object.__new__(Session)
    session._id = row["id"]
    session._user_id = row["user_id"]
    session._token_hash = row["token_hash"]
    session._expires_at = _as_utc(row["expires_at"])
    session._created_at = _as_utc(row["created_at"])
    return session


def _is_unique_violation(error: IntegrityError) -> bool:
    original = getattr(error, "orig", None)
    sqlstate = getattr(original, "sqlstate", None)
    if sqlstate == "23505":
        return True
    return "unique" in str(error).lower()


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, user: User) -> None:
        await self._connection.execute(
            insert(USERS_TABLE).values(
                id=user.id,
                status=user.status.value,
                display_name=user.display_name,
                avatar_url=user.avatar_url,
                created_at=user.created_at,
            )
        )

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self._connection.execute(
            select(USERS_TABLE).where(USERS_TABLE.c.id == user_id)
        )
        row = result.mappings().one_or_none()
        return _restore_user(row) if row is not None else None

    async def list_by_ids(self, user_ids: Sequence[UUID]) -> list[User]:
        if not user_ids:
            return []
        result = await self._connection.execute(
            select(USERS_TABLE).where(USERS_TABLE.c.id.in_(list(user_ids)))
        )
        return [_restore_user(row) for row in result.mappings().all()]

    async def update(self, user: User) -> None:
        await self._connection.execute(
            update(USERS_TABLE)
            .where(USERS_TABLE.c.id == user.id)
            .values(
                display_name=user.display_name,
                avatar_url=user.avatar_url,
            )
        )

    async def search_by_display_name(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[User]:
        # SQLite (демо-режим) не умеет регистронезависимый LIKE для кириллицы,
        # поэтому сравниваем через casefold в Python. Пользователей в учебном
        # проекте немного, а на PostgreSQL запрос можно оптимизировать позже.
        statement = select(USERS_TABLE).where(USERS_TABLE.c.display_name.is_not(None))
        if exclude_user_id is not None:
            statement = statement.where(USERS_TABLE.c.id != exclude_user_id)
        statement = statement.order_by(USERS_TABLE.c.created_at.desc(), USERS_TABLE.c.id).limit(
            1000
        )
        result = await self._connection.execute(statement)
        needle = query.casefold()
        matches: list[User] = []
        for row in result.mappings().all():
            user = _restore_user(row)
            if user.display_name and needle in user.display_name.casefold():
                matches.append(user)
                if len(matches) == limit:
                    break
        return matches


class SqlAlchemyIdentityRepository(IdentityRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, identity: Identity) -> None:
        try:
            await self._connection.execute(
                insert(IDENTITY_TABLE).values(
                    id=identity.id,
                    user_id=identity.user_id,
                    type=identity.identity_type.value,
                    identifier=identity.identifier,
                    created_at=identity.created_at,
                )
            )
        except IntegrityError as error:
            if _is_unique_violation(error):
                raise IdentityAlreadyExistsError(
                    "Этот идентификатор уже зарегистрирован"
                ) from error
            raise

    async def find_by_identifier(
        self, identity_type: IdentityType, identifier: str
    ) -> Identity | None:
        result = await self._connection.execute(
            select(IDENTITY_TABLE).where(
                IDENTITY_TABLE.c.type == identity_type.value,
                IDENTITY_TABLE.c.identifier == identifier,
            )
        )
        row = result.mappings().one_or_none()
        return _restore_identity(row) if row is not None else None

    async def identifier_exists(self, identity_type: IdentityType, identifier: str) -> bool:
        result = await self._connection.execute(
            select(IDENTITY_TABLE.c.id)
            .where(
                IDENTITY_TABLE.c.type == identity_type.value,
                IDENTITY_TABLE.c.identifier == identifier,
            )
            .limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def list_by_user_id(self, user_id: UUID) -> list[Identity]:
        result = await self._connection.execute(
            select(IDENTITY_TABLE)
            .where(IDENTITY_TABLE.c.user_id == user_id)
            .order_by(IDENTITY_TABLE.c.created_at, IDENTITY_TABLE.c.id)
        )
        return [_restore_identity(row) for row in result.mappings().all()]

    async def list_by_user_ids(self, user_ids: Sequence[UUID]) -> list[Identity]:
        if not user_ids:
            return []
        result = await self._connection.execute(
            select(IDENTITY_TABLE)
            .where(IDENTITY_TABLE.c.user_id.in_(list(user_ids)))
            .order_by(IDENTITY_TABLE.c.created_at, IDENTITY_TABLE.c.id)
        )
        return [_restore_identity(row) for row in result.mappings().all()]

    async def search(
        self,
        query: str,
        *,
        exclude_user_id: UUID | None = None,
        limit: int = 20,
    ) -> list[Identity]:
        statement = select(IDENTITY_TABLE).where(
            IDENTITY_TABLE.c.identifier.icontains(query, autoescape=True)
        )
        if exclude_user_id is not None:
            statement = statement.where(IDENTITY_TABLE.c.user_id != exclude_user_id)
        statement = statement.order_by(
            IDENTITY_TABLE.c.identifier,
            IDENTITY_TABLE.c.created_at,
            IDENTITY_TABLE.c.id,
        ).limit(limit)
        result = await self._connection.execute(statement)
        return [_restore_identity(row) for row in result.mappings().all()]


class SqlAlchemyCredentialRepository(CredentialRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, credential: Credential) -> None:
        await self._connection.execute(
            insert(CREDENTIAL_TABLE).values(
                id=credential.id,
                user_id=credential.user_id,
                type=credential.credential_type.value,
                secret=credential.secret,
                created_at=credential.created_at,
            )
        )

    async def get_by_user_and_type(
        self, user_id: UUID, credential_type: CredentialType
    ) -> Credential | None:
        result = await self._connection.execute(
            select(CREDENTIAL_TABLE).where(
                CREDENTIAL_TABLE.c.user_id == user_id,
                CREDENTIAL_TABLE.c.type == credential_type.value,
            )
        )
        row = result.mappings().one_or_none()
        return _restore_credential(row) if row is not None else None


class SqlAlchemySessionRepository(SessionRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, session: Session) -> None:
        await self._connection.execute(
            insert(SESSIONS_TABLE).values(
                id=session.id,
                user_id=session.user_id,
                token_hash=session.token_hash,
                expires_at=session.expires_at,
                created_at=session.created_at,
            )
        )

    async def get_by_token_hash(self, token_hash: str) -> Session | None:
        result = await self._connection.execute(
            select(SESSIONS_TABLE).where(SESSIONS_TABLE.c.token_hash == token_hash)
        )
        row = result.mappings().one_or_none()
        return _restore_session(row) if row is not None else None

    async def delete_by_id(self, session_id: UUID) -> None:
        await self._connection.execute(
            delete(SESSIONS_TABLE).where(SESSIONS_TABLE.c.id == session_id)
        )

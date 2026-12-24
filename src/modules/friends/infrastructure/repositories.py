from abc import ABC, abstractmethod
from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, insert, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from modules.friends.domain.entities import Friendship
from modules.friends.domain.exceptions import FriendRequestAlreadyExistsError
from modules.friends.domain.value_objects import FriendshipStatus
from modules.friends.infrastructure.tables import FRIENDSHIPS_TABLE

# ---------------------------------------------------------------------------
# Интерфейс репозитория и его SQLAlchemy-реализация лежат в одном файле.
# ---------------------------------------------------------------------------


class FriendshipRepository(ABC):
    @abstractmethod
    async def add(self, friendship: Friendship) -> None: ...

    @abstractmethod
    async def get_by_id(self, friendship_id: UUID) -> Friendship | None: ...

    @abstractmethod
    async def get_between(self, user_a: UUID, user_b: UUID) -> Friendship | None: ...

    @abstractmethod
    async def update(self, friendship: Friendship) -> None: ...

    @abstractmethod
    async def delete(self, friendship_id: UUID) -> None: ...

    @abstractmethod
    async def list_accepted(self, user_id: UUID) -> list[Friendship]: ...

    @abstractmethod
    async def list_pending_incoming(self, user_id: UUID) -> list[Friendship]: ...

    @abstractmethod
    async def list_pending_outgoing(self, user_id: UUID) -> list[Friendship]: ...


def _as_utc(value: datetime) -> datetime:
    """PostgreSQL возвращает aware datetime, SQLite в тестах — naive."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _restore_friendship(row: Mapping) -> Friendship:
    friendship = object.__new__(Friendship)
    friendship._id = row["id"]
    friendship._user_low_id = row["user_low_id"]
    friendship._user_high_id = row["user_high_id"]
    friendship._requester_id = row["requester_id"]
    friendship._status = FriendshipStatus(row["status"])
    friendship._created_at = _as_utc(row["created_at"])
    friendship._updated_at = _as_utc(row["updated_at"])
    return friendship


def _is_unique_violation(error: IntegrityError) -> bool:
    original = getattr(error, "orig", None)
    if getattr(original, "sqlstate", None) == "23505":
        return True
    return "unique" in str(error).lower()


class SqlAlchemyFriendshipRepository(FriendshipRepository):
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def add(self, friendship: Friendship) -> None:
        try:
            await self._connection.execute(
                insert(FRIENDSHIPS_TABLE).values(
                    id=friendship.id,
                    user_low_id=friendship.user_low_id,
                    user_high_id=friendship.user_high_id,
                    requester_id=friendship.requester_id,
                    status=friendship.status.value,
                    created_at=friendship.created_at,
                    updated_at=friendship.updated_at,
                )
            )
        except IntegrityError as error:
            if _is_unique_violation(error):
                raise FriendRequestAlreadyExistsError("Заявка уже существует") from error
            raise

    async def get_by_id(self, friendship_id: UUID) -> Friendship | None:
        result = await self._connection.execute(
            select(FRIENDSHIPS_TABLE).where(FRIENDSHIPS_TABLE.c.id == friendship_id)
        )
        row = result.mappings().one_or_none()
        return _restore_friendship(row) if row is not None else None

    async def get_between(self, user_a: UUID, user_b: UUID) -> Friendship | None:
        if user_a == user_b:
            return None
        low_id, high_id = sorted((user_a, user_b))
        result = await self._connection.execute(
            select(FRIENDSHIPS_TABLE).where(
                FRIENDSHIPS_TABLE.c.user_low_id == low_id,
                FRIENDSHIPS_TABLE.c.user_high_id == high_id,
            )
        )
        row = result.mappings().one_or_none()
        return _restore_friendship(row) if row is not None else None

    async def update(self, friendship: Friendship) -> None:
        await self._connection.execute(
            update(FRIENDSHIPS_TABLE)
            .where(FRIENDSHIPS_TABLE.c.id == friendship.id)
            .values(
                status=friendship.status.value,
                updated_at=friendship.updated_at,
            )
        )

    async def delete(self, friendship_id: UUID) -> None:
        await self._connection.execute(
            delete(FRIENDSHIPS_TABLE).where(FRIENDSHIPS_TABLE.c.id == friendship_id)
        )

    async def list_accepted(self, user_id: UUID) -> list[Friendship]:
        result = await self._connection.execute(
            select(FRIENDSHIPS_TABLE)
            .where(
                FRIENDSHIPS_TABLE.c.status == FriendshipStatus.ACCEPTED.value,
                or_(
                    FRIENDSHIPS_TABLE.c.user_low_id == user_id,
                    FRIENDSHIPS_TABLE.c.user_high_id == user_id,
                ),
            )
            .order_by(FRIENDSHIPS_TABLE.c.updated_at.desc(), FRIENDSHIPS_TABLE.c.id)
        )
        return [_restore_friendship(row) for row in result.mappings().all()]

    async def list_pending_incoming(self, user_id: UUID) -> list[Friendship]:
        result = await self._connection.execute(
            select(FRIENDSHIPS_TABLE)
            .where(
                FRIENDSHIPS_TABLE.c.status == FriendshipStatus.PENDING.value,
                FRIENDSHIPS_TABLE.c.requester_id != user_id,
                or_(
                    FRIENDSHIPS_TABLE.c.user_low_id == user_id,
                    FRIENDSHIPS_TABLE.c.user_high_id == user_id,
                ),
            )
            .order_by(FRIENDSHIPS_TABLE.c.created_at.desc(), FRIENDSHIPS_TABLE.c.id)
        )
        return [_restore_friendship(row) for row in result.mappings().all()]

    async def list_pending_outgoing(self, user_id: UUID) -> list[Friendship]:
        result = await self._connection.execute(
            select(FRIENDSHIPS_TABLE)
            .where(
                FRIENDSHIPS_TABLE.c.status == FriendshipStatus.PENDING.value,
                FRIENDSHIPS_TABLE.c.requester_id == user_id,
            )
            .order_by(FRIENDSHIPS_TABLE.c.created_at.desc(), FRIENDSHIPS_TABLE.c.id)
        )
        return [_restore_friendship(row) for row in result.mappings().all()]

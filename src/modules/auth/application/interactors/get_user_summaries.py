from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        IdentityRepository,
        UserRepository,
    )


@dataclass(frozen=True, slots=True)
class GetUserSummariesDTO:
    user_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class UserSummaryDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    status: str
    avatar_url: str | None


class GetUserSummariesInteractor:
    """Возвращает краткие карточки пользователей по их идентификаторам."""

    def __init__(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._users = users
        self._identities = identities
        self._transaction_manager = transaction_manager

    async def execute(self, dto: GetUserSummariesDTO) -> list[UserSummaryDTO]:
        unique_user_ids = tuple(dict.fromkeys(dto.user_ids))
        if not unique_user_ids:
            return []

        users = await self._users.list_by_ids(unique_user_ids)
        identities = await self._identities.list_by_user_ids(unique_user_ids)

        primary_identity = {}
        for identity in identities:
            primary_identity.setdefault(identity.user_id, identity)

        summaries: list[UserSummaryDTO] = []
        for user in users:
            identity = primary_identity.get(user.id)
            summaries.append(
                UserSummaryDTO(
                    user_id=user.id,
                    display_name=(
                        user.display_name or (identity.identifier if identity else "Пользователь")
                    ),
                    identity_type=identity.identity_type.value if identity else "unknown",
                    status=user.status.value,
                    avatar_url=user.avatar_url,
                )
            )
        return summaries

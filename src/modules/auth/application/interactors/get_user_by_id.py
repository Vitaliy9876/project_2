from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import UserRepository


@dataclass(frozen=True, slots=True)
class GetUserByIdDTO:
    user_id: UUID


@dataclass(frozen=True, slots=True)
class GetUserByIdResultDTO:
    user_id: UUID
    status: str
    created_at: datetime


class GetUserByIdInteractor:
    def __init__(
        self,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._users = users
        self._transaction_manager = transaction_manager

    async def execute(self, dto: GetUserByIdDTO) -> GetUserByIdResultDTO | None:
        user = await self._users.get_by_id(dto.user_id)
        if user is None:
            return None
        return GetUserByIdResultDTO(
            user_id=user.id,
            status=user.status.value,
            created_at=user.created_at,
        )

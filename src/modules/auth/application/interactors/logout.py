from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from core.identity_provider import IdentityProvider

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import SessionRepository


@dataclass(frozen=True, slots=True)
class LogoutDTO:
    pass


class LogoutInteractor:
    def __init__(
        self,
        identity_provider: IdentityProvider,
        sessions: SessionRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._sessions = sessions
        self._transaction_manager = transaction_manager

    async def execute(self, dto: LogoutDTO) -> None:
        session_id = await self._identity_provider.get_current_session_id()
        await self._sessions.delete_by_id(session_id)
        await self._transaction_manager.commit()

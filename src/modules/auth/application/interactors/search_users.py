from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.application.errors import InvalidSearchQueryError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.repositories import (
        IdentityRepository,
        UserRepository,
    )

SEARCH_QUERY_MAX_LENGTH = 100
SEARCH_LIMIT_MAX = 50


@dataclass(frozen=True, slots=True)
class SearchUsersDTO:
    query: str
    limit: int = 20


@dataclass(frozen=True, slots=True)
class UserSearchResultDTO:
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None


class SearchUsersInteractor:
    """Ищет пользователей по имени, email, телефону или логину."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        identities: IdentityRepository,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._identities = identities
        self._users = users
        self._transaction_manager = transaction_manager

    async def execute(self, dto: SearchUsersDTO) -> list[UserSearchResultDTO]:
        current_user_id = await self._identity_provider.get_current_user_id()

        query = dto.query.strip()
        if not query or len(query) > SEARCH_QUERY_MAX_LENGTH:
            raise InvalidSearchQueryError(
                f"Поисковый запрос должен содержать от 1 до {SEARCH_QUERY_MAX_LENGTH} символов"
            )
        limit = min(max(dto.limit, 1), SEARCH_LIMIT_MAX)

        identity_matches = await self._identities.search(
            query,
            exclude_user_id=current_user_id,
            limit=limit * 3,
        )
        name_matches = await self._users.search_by_display_name(
            query,
            exclude_user_id=current_user_id,
            limit=limit * 2,
        )

        ordered_user_ids = list(
            dict.fromkeys(
                [identity.user_id for identity in identity_matches]
                + [user.id for user in name_matches]
            )
        )
        if not ordered_user_ids:
            return []

        users = await self._users.list_by_ids(ordered_user_ids)
        user_by_id = {user.id: user for user in users}
        identities = await self._identities.list_by_user_ids(ordered_user_ids)
        primary_identity = {}
        for identity in identities:
            primary_identity.setdefault(identity.user_id, identity)
        matched_identity_types = {
            identity.user_id: identity.identity_type.value for identity in identity_matches
        }

        results: list[UserSearchResultDTO] = []
        for user_id in ordered_user_ids:
            user = user_by_id.get(user_id)
            if user is None:
                continue
            identity = primary_identity.get(user_id)
            display_name = user.display_name or (
                identity.identifier if identity else "Пользователь"
            )
            identity_type = matched_identity_types.get(user_id) or (
                identity.identity_type.value if identity else "unknown"
            )
            results.append(
                UserSearchResultDTO(
                    user_id=user.id,
                    display_name=display_name,
                    identity_type=identity_type,
                    avatar_url=user.avatar_url,
                )
            )
            if len(results) == limit:
                break
        return results

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from core.identity_provider import IdentityProvider
from modules.auth.domain.exceptions import InvalidAvatarError, UnauthorizedError

if TYPE_CHECKING:
    from core.database.transaction_manager import TransactionManager
    from modules.auth.infrastructure.avatar_storage import AvatarStorage
    from modules.auth.infrastructure.repositories import UserRepository

AVATAR_MAX_SIZE_BYTES = 5 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class UploadAvatarDTO:
    content: bytes


@dataclass(frozen=True, slots=True)
class AvatarDTO:
    user_id: UUID
    avatar_url: str


def _detect_image_extension(content: bytes) -> str | None:
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return None


class UploadAvatarInteractor:
    """Загружает новое фото профиля текущего пользователя."""

    def __init__(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        avatar_storage: AvatarStorage,
        transaction_manager: TransactionManager,
    ) -> None:
        self._identity_provider = identity_provider
        self._users = users
        self._avatar_storage = avatar_storage
        self._transaction_manager = transaction_manager

    async def execute(self, dto: UploadAvatarDTO) -> AvatarDTO:
        user_id = await self._identity_provider.get_current_user_id()
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Пользователь не найден")

        if not dto.content:
            raise InvalidAvatarError("Файл не выбран или пустой")
        if len(dto.content) > AVATAR_MAX_SIZE_BYTES:
            raise InvalidAvatarError("Фото слишком большое — максимальный размер 5 МБ")
        extension = _detect_image_extension(dto.content)
        if extension is None:
            raise InvalidAvatarError("Поддерживаются фото в формате JPG, PNG или WebP")

        old_url = user.avatar_url
        new_url = await self._avatar_storage.save(dto.content, extension)
        user.change_avatar(new_url)
        try:
            await self._users.update(user)
            await self._transaction_manager.commit()
        except Exception:
            user.change_avatar(old_url)
            await self._avatar_storage.delete(new_url)
            raise

        await self._avatar_storage.delete(old_url)
        return AvatarDTO(user_id=user.id, avatar_url=new_url)

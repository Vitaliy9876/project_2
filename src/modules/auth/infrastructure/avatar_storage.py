import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from uuid import uuid4

AVATAR_URL_PREFIX = "/media/avatars/"


class AvatarStorage(ABC):
    """Хранилище файлов фото профиля. Интерфейс и реализация лежат рядом."""

    @abstractmethod
    async def save(self, content: bytes, extension: str) -> str: ...

    @abstractmethod
    async def delete(self, public_url: str | None) -> None: ...


class LocalAvatarStorage(AvatarStorage):
    """Хранит фото в локальном каталоге и раздаёт их как ``/media/avatars/...``."""

    def __init__(self, media_dir: Path) -> None:
        self._avatars_dir = media_dir / "avatars"

    async def save(self, content: bytes, extension: str) -> str:
        filename = f"{uuid4().hex}{extension}"
        path = self._avatars_dir / filename

        def _write() -> None:
            self._avatars_dir.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

        await asyncio.to_thread(_write)
        return f"{AVATAR_URL_PREFIX}{filename}"

    async def delete(self, public_url: str | None) -> None:
        if not public_url or not public_url.startswith(AVATAR_URL_PREFIX):
            return
        filename = public_url[len(AVATAR_URL_PREFIX) :]
        if not filename or "/" in filename or "\\" in filename or filename in {".", ".."}:
            return
        path = self._avatars_dir / filename

        def _unlink() -> None:
            path.unlink(missing_ok=True)

        await asyncio.to_thread(_unlink)

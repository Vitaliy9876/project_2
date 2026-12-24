import hashlib
import secrets
from abc import ABC, abstractmethod

from pwdlib import PasswordHash

# ---------------------------------------------------------------------------
# Интерфейсы сервисов безопасности.
# Лежат в том же слое и файле, что и реализации.
# ---------------------------------------------------------------------------


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, password_hash: str) -> bool: ...


class SessionTokenService(ABC):
    @abstractmethod
    def generate(self) -> tuple[str, str]:
        """Возвращает пару (сырой токен для клиента, хеш токена для БД)."""
        ...

    @abstractmethod
    def hash(self, token: str) -> str: ...


def hash_session_token(token: str) -> str:
    """Единая функция хеширования токена сессии (SHA-256 hex)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class Argon2PasswordHasher(PasswordHasher):
    """Хеширование паролей через Argon2id (рекомендованная конфигурация pwdlib)."""

    def __init__(self) -> None:
        self._password_hash = PasswordHash.recommended()

    def hash(self, password: str) -> str:
        return self._password_hash.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return self._password_hash.verify(password, password_hash)
        except Exception:
            # Повреждённый или неизвестный формат хеша трактуем как неверный пароль.
            return False


class SecretsSessionTokenService(SessionTokenService):
    """Генерирует криптостойкий токен и хранит в БД только его SHA-256."""

    def generate(self) -> tuple[str, str]:
        token = secrets.token_urlsafe(32)
        return token, self.hash(token)

    def hash(self, token: str) -> str:
        return hash_session_token(token)

from datetime import UTC, datetime
from uuid import UUID, uuid4

from modules.auth.domain.exceptions import (
    InvalidAvatarError,
    InvalidCredentialError,
    InvalidDisplayNameError,
    SessionExpiredError,
    UserBlockedError,
)
from modules.auth.domain.value_objects import (
    CredentialType,
    IdentityType,
    UserStatus,
    normalize_identifier,
)

DISPLAY_NAME_MAX_LENGTH = 80
AVATAR_URL_MAX_LENGTH = 255


def _utc_now() -> datetime:
    return datetime.now(UTC)


class User:
    """Пользователь сервиса.

    Экземпляр создаётся только через ``User.create``. При загрузке из БД
    инфраструктурный слой восстанавливает приватные атрибуты напрямую,
    не вызывая ``create``.
    """

    _id: UUID
    _status: UserStatus
    _created_at: datetime
    _display_name: str | None
    _avatar_url: str | None

    @classmethod
    def create(
        cls,
        *,
        status: UserStatus = UserStatus.ACTIVE,
        display_name: str | None = None,
        now: datetime | None = None,
    ) -> "User":
        user = object.__new__(cls)
        user._id = uuid4()
        user._status = UserStatus(status)
        user._created_at = now or _utc_now()
        user._display_name = None
        user._avatar_url = None
        if display_name is not None:
            user.change_display_name(display_name)
        return user

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def status(self) -> UserStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def display_name(self) -> str | None:
        return self._display_name

    @property
    def avatar_url(self) -> str | None:
        return self._avatar_url

    @property
    def is_active(self) -> bool:
        return self._status is UserStatus.ACTIVE

    def change_display_name(self, display_name: str) -> None:
        normalized = display_name.strip()
        if not normalized or len(normalized) > DISPLAY_NAME_MAX_LENGTH:
            raise InvalidDisplayNameError(
                f"Имя должно содержать от 1 до {DISPLAY_NAME_MAX_LENGTH} символов"
            )
        self._display_name = normalized

    def change_avatar(self, avatar_url: str | None) -> None:
        if avatar_url is not None and (
            not avatar_url.strip() or len(avatar_url) > AVATAR_URL_MAX_LENGTH
        ):
            raise InvalidAvatarError("Некорректная ссылка на фото профиля")
        self._avatar_url = avatar_url

    def ensure_can_authenticate(self) -> None:
        if not self.is_active:
            raise UserBlockedError("Аккаунт заблокирован")


class Identity:
    """Идентификатор входа: email, телефон или логин."""

    _id: UUID
    _user_id: UUID
    _identity_type: IdentityType
    _identifier: str
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        user_id: UUID,
        identity_type: IdentityType,
        identifier: str,
    ) -> "Identity":
        normalized_type = (
            identity_type
            if isinstance(identity_type, IdentityType)
            else IdentityType(identity_type)
        )
        normalized_identifier = normalize_identifier(normalized_type, identifier)

        identity = object.__new__(cls)
        identity._id = uuid4()
        identity._user_id = user_id
        identity._identity_type = normalized_type
        identity._identifier = normalized_identifier
        identity._created_at = _utc_now()
        return identity

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def identity_type(self) -> IdentityType:
        return self._identity_type

    @property
    def identifier(self) -> str:
        return self._identifier

    @property
    def created_at(self) -> datetime:
        return self._created_at


class Credential:
    """Секрет пользователя (например, хеш пароля)."""

    _id: UUID
    _user_id: UUID
    _credential_type: CredentialType
    _secret: str
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        user_id: UUID,
        credential_type: CredentialType,
        secret: str,
    ) -> "Credential":
        normalized_type = (
            credential_type
            if isinstance(credential_type, CredentialType)
            else CredentialType(credential_type)
        )
        if not secret:
            raise InvalidCredentialError("Секрет не может быть пустым")
        if len(secret) > 255:
            raise InvalidCredentialError("Секрет превышает допустимую длину")

        credential = object.__new__(cls)
        credential._id = uuid4()
        credential._user_id = user_id
        credential._credential_type = normalized_type
        credential._secret = secret
        credential._created_at = _utc_now()
        return credential

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def credential_type(self) -> CredentialType:
        return self._credential_type

    @property
    def secret(self) -> str:
        return self._secret

    @property
    def created_at(self) -> datetime:
        return self._created_at


class Session:
    """Серверная сессия пользователя. В БД хранится только хеш токена."""

    _id: UUID
    _user_id: UUID
    _token_hash: str
    _expires_at: datetime
    _created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> "Session":
        if not token_hash:
            raise InvalidCredentialError("Хеш токена сессии не может быть пустым")
        if expires_at.tzinfo is None:
            raise InvalidCredentialError("Время истечения сессии должно быть часовым поясом")

        session = object.__new__(cls)
        session._id = uuid4()
        session._user_id = user_id
        session._token_hash = token_hash
        session._expires_at = expires_at
        session._created_at = _utc_now()
        return session

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def token_hash(self) -> str:
        return self._token_hash

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    @property
    def created_at(self) -> datetime:
        return self._created_at

    def is_expired(self, now: datetime | None = None) -> bool:
        return self._expires_at <= (now or _utc_now())

    def ensure_valid(self, now: datetime | None = None) -> None:
        if self.is_expired(now):
            raise SessionExpiredError("Сессия истекла. Войдите снова")

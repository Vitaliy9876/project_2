import re
from enum import StrEnum

from modules.auth.domain.exceptions import (
    InvalidIdentifierError,
    InvalidIdentityTypeError,
)


class UserStatus(StrEnum):
    ACTIVE = "active"
    BLOCKED = "blocked"


class IdentityType(StrEnum):
    EMAIL = "email"
    PHONE = "phone"
    USERNAME = "username"


class CredentialType(StrEnum):
    PASSWORD = "password"


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,31}$")
_PHONE_CHARS_RE = re.compile(r"^\+?[0-9()\-.\s]+$")


def parse_identity_type(raw: str) -> IdentityType:
    try:
        return IdentityType(raw.strip().lower())
    except ValueError as exc:
        raise InvalidIdentityTypeError(
            "Тип идентификатора должен быть одним из: email, phone, username"
        ) from exc


def detect_identity_type(raw: str) -> IdentityType:
    """Определяет тип идентификатора для входа по его виду."""
    value = raw.strip()
    if "@" in value:
        return IdentityType.EMAIL

    digits = re.sub(r"\D", "", value)
    if value and _PHONE_CHARS_RE.fullmatch(value) and 10 <= len(digits) <= 15:
        return IdentityType.PHONE

    return IdentityType.USERNAME


def normalize_identifier(identity_type: IdentityType, raw: str) -> str:
    """Приводит идентификатор к каноническому виду и проверяет формат."""
    value = raw.strip()

    if identity_type is IdentityType.EMAIL:
        normalized = value.lower()
        if len(normalized) > 254 or not _EMAIL_RE.fullmatch(normalized):
            raise InvalidIdentifierError("Введите корректный адрес электронной почты")
        return normalized

    if identity_type is IdentityType.PHONE:
        if not value or not _PHONE_CHARS_RE.fullmatch(value):
            raise InvalidIdentifierError("Введите корректный номер телефона")
        digits = re.sub(r"\D", "", value)
        if len(digits) == 11 and digits.startswith("8"):
            digits = "7" + digits[1:]
        elif len(digits) == 10:
            digits = "7" + digits
        if not 11 <= len(digits) <= 15:
            raise InvalidIdentifierError("Введите корректный номер телефона")
        return f"+{digits}"

    if identity_type is IdentityType.USERNAME:
        normalized = value.lower()
        if not _USERNAME_RE.fullmatch(normalized):
            raise InvalidIdentifierError(
                "Логин: от 3 до 32 символов, начинается с латинской буквы, "
                "допускаются латинские буквы, цифры и «_»"
            )
        return normalized

    raise InvalidIdentityTypeError("Неизвестный тип идентификатора")

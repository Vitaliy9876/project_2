class AuthError(Exception):
    """Базовое исключение домена auth."""


class AuthValidationError(AuthError):
    """Нарушены правила валидации доменных значений."""


class InvalidIdentityTypeError(AuthValidationError):
    """Неизвестный тип идентификатора."""


class InvalidIdentifierError(AuthValidationError):
    """Идентификатор не соответствует формату выбранного типа."""


class InvalidCredentialError(AuthValidationError):
    """Некорректные данные доступа."""


class InvalidDisplayNameError(AuthValidationError):
    """Имя пользователя пустое или слишком длинное."""


class InvalidAvatarError(AuthValidationError):
    """Фото профиля не прошло проверку формата или размера."""


class IdentityAlreadyExistsError(AuthError):
    """Идентификатор уже занят другим пользователем."""


class InvalidCredentialsError(AuthError):
    """Неверный идентификатор или пароль."""


class UnauthorizedError(AuthError):
    """Запрос не аутентифицирован."""


class SessionExpiredError(UnauthorizedError):
    """Срок действия сессии истёк."""


class UserBlockedError(AuthError):
    """Пользователь заблокирован."""


class UserNotFoundError(AuthError):
    """Пользователь не найден."""

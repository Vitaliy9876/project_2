class WeakPasswordError(Exception):
    """Пароль не удовлетворяет политике безопасности."""


class InvalidSearchQueryError(Exception):
    """Поисковый запрос пустой или слишком длинный."""

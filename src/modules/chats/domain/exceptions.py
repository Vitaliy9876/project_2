class ChatsError(Exception):
    """Базовое исключение домена чатов."""


class CannotChatWithSelfError(ChatsError):
    """Нельзя открыть личный чат с самим собой."""


class InvalidChatTitleError(ChatsError):
    """Название группового чата пустое или слишком длинное."""


class InvalidGroupMembersError(ChatsError):
    """Для группового чата недостаточно участников."""


class InvalidMessageTextError(ChatsError):
    """Текст сообщения пустой или слишком длинный."""


class ChatNotFoundError(ChatsError):
    """Чат не найден."""


class ChatAccessDeniedError(ChatsError):
    """Текущий пользователь не состоит в чате."""


class ChatParticipantNotFoundError(ChatsError):
    """Один из участников чата не найден."""


class DirectChatAlreadyExistsError(ChatsError):
    """Личный чат между пользователями уже создан."""

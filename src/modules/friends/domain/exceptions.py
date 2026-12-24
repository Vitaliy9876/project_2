class FriendsError(Exception):
    """Базовое исключение домена друзей."""


class CannotAddSelfError(FriendsError):
    """Нельзя отправить заявку самому себе."""


class UserNotFoundError(FriendsError):
    """Пользователь, которого добавляют в друзья, не найден."""


class FriendshipNotFoundError(FriendsError):
    """Заявка или дружеская связь не найдена."""


class FriendRequestAlreadyExistsError(FriendsError):
    """Между пользователями уже есть заявка или дружба."""


class AlreadyFriendsError(FriendsError):
    """Пользователи уже являются друзьями."""


class FriendshipAccessDeniedError(FriendsError):
    """Действие с заявкой недоступно текущему пользователю."""


class FriendshipStateError(FriendsError):
    """Действие недопустимо в текущем статусе заявки."""

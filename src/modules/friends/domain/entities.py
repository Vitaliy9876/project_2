from datetime import UTC, datetime
from uuid import UUID, uuid4

from modules.friends.domain.exceptions import (
    CannotAddSelfError,
    FriendshipAccessDeniedError,
    FriendshipStateError,
)
from modules.friends.domain.value_objects import FriendshipStatus


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Friendship:
    """Связь между двумя пользователями: заявка или подтверждённая дружба.

    Пара пользователей хранится в каноническом порядке (``user_low_id < user_high_id``),
    а ``requester_id`` помнит, кто именно отправил заявку. Создаётся только через
    ``Friendship.create_request``; инфраструктура восстанавливает объект из БД напрямую.
    """

    _id: UUID
    _user_low_id: UUID
    _user_high_id: UUID
    _requester_id: UUID
    _status: FriendshipStatus
    _created_at: datetime
    _updated_at: datetime

    @classmethod
    def create_request(
        cls,
        *,
        requester_id: UUID,
        addressee_id: UUID,
        now: datetime | None = None,
    ) -> "Friendship":
        if requester_id == addressee_id:
            raise CannotAddSelfError("Нельзя добавить в друзья самого себя")

        timestamp = now or _utc_now()
        user_low_id, user_high_id = sorted((requester_id, addressee_id))

        friendship = object.__new__(cls)
        friendship._id = uuid4()
        friendship._user_low_id = user_low_id
        friendship._user_high_id = user_high_id
        friendship._requester_id = requester_id
        friendship._status = FriendshipStatus.PENDING
        friendship._created_at = timestamp
        friendship._updated_at = timestamp
        return friendship

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def user_low_id(self) -> UUID:
        return self._user_low_id

    @property
    def user_high_id(self) -> UUID:
        return self._user_high_id

    @property
    def requester_id(self) -> UUID:
        return self._requester_id

    @property
    def addressee_id(self) -> UUID:
        if self._requester_id == self._user_low_id:
            return self._user_high_id
        return self._user_low_id

    @property
    def status(self) -> FriendshipStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def is_accepted(self) -> bool:
        return self._status is FriendshipStatus.ACCEPTED

    def is_participant(self, user_id: UUID) -> bool:
        return user_id in (self._user_low_id, self._user_high_id)

    def other_user_id(self, user_id: UUID) -> UUID:
        if user_id == self._user_low_id:
            return self._user_high_id
        if user_id == self._user_high_id:
            return self._user_low_id
        raise FriendshipAccessDeniedError("Пользователь не участвует в этой связи")

    def accept(self, actor_id: UUID, now: datetime | None = None) -> None:
        if actor_id != self.addressee_id:
            raise FriendshipAccessDeniedError("Принять заявку может только её получатель")
        if self._status is not FriendshipStatus.PENDING:
            raise FriendshipStateError("Заявка уже принята")
        self._status = FriendshipStatus.ACCEPTED
        self._updated_at = now or _utc_now()

    def ensure_can_be_declined_by(self, actor_id: UUID) -> None:
        if actor_id != self.addressee_id:
            raise FriendshipAccessDeniedError("Отклонить заявку может только её получатель")
        if self._status is not FriendshipStatus.PENDING:
            raise FriendshipStateError("Заявка уже принята и не может быть отклонена")

    def ensure_can_be_cancelled_by(self, actor_id: UUID) -> None:
        if actor_id != self._requester_id:
            raise FriendshipAccessDeniedError("Отменить заявку может только её отправитель")
        if self._status is not FriendshipStatus.PENDING:
            raise FriendshipStateError("Заявка уже принята и не может быть отменена")

    def ensure_can_be_removed_by(self, actor_id: UUID) -> None:
        if not self.is_participant(actor_id):
            raise FriendshipAccessDeniedError("Пользователь не участвует в этой связи")
        if self._status is not FriendshipStatus.ACCEPTED:
            raise FriendshipStateError("Заявка ещё не принята")

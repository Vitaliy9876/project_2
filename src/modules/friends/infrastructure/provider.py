from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncConnection

from core.database.transaction_manager import TransactionManager
from core.identity_provider import IdentityProvider
from modules.auth.presentation.facade import AuthFacade
from modules.friends.application.interactors.accept_request import AcceptFriendRequestInteractor
from modules.friends.application.interactors.cancel_request import CancelFriendRequestInteractor
from modules.friends.application.interactors.decline_request import DeclineFriendRequestInteractor
from modules.friends.application.interactors.get_friend_ids import GetFriendIdsInteractor
from modules.friends.application.interactors.get_friendship_status import (
    GetFriendshipStatusInteractor,
)
from modules.friends.application.interactors.list_friends import ListFriendsInteractor
from modules.friends.application.interactors.list_requests import ListFriendRequestsInteractor
from modules.friends.application.interactors.remove_friend import RemoveFriendInteractor
from modules.friends.application.interactors.send_request import SendFriendRequestInteractor
from modules.friends.infrastructure.repositories import (
    FriendshipRepository,
    SqlAlchemyFriendshipRepository,
)


class FriendsInfrastructureProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def friendship_repository(self, connection: AsyncConnection) -> FriendshipRepository:
        return SqlAlchemyFriendshipRepository(connection)

    @provide(scope=Scope.REQUEST)
    def send_friend_request_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> SendFriendRequestInteractor:
        return SendFriendRequestInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_friends_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> ListFriendsInteractor:
        return ListFriendsInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_friend_requests_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> ListFriendRequestsInteractor:
        return ListFriendRequestsInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def accept_friend_request_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> AcceptFriendRequestInteractor:
        return AcceptFriendRequestInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def decline_friend_request_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> DeclineFriendRequestInteractor:
        return DeclineFriendRequestInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def cancel_friend_request_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> CancelFriendRequestInteractor:
        return CancelFriendRequestInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def remove_friend_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> RemoveFriendInteractor:
        return RemoveFriendInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_friend_ids_interactor(
        self,
        friendships: FriendshipRepository,
        transaction_manager: TransactionManager,
    ) -> GetFriendIdsInteractor:
        return GetFriendIdsInteractor(
            friendships=friendships,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_friendship_status_interactor(
        self,
        identity_provider: IdentityProvider,
        friendships: FriendshipRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> GetFriendshipStatusInteractor:
        return GetFriendshipStatusInteractor(
            identity_provider=identity_provider,
            friendships=friendships,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

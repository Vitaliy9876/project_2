from dishka import Provider, Scope, provide

from modules.friends.application.interactors.get_friend_ids import GetFriendIdsInteractor
from modules.friends.presentation.facade import FriendsFacade


class FriendsPresentationProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def friends_facade(self, get_friend_ids: GetFriendIdsInteractor) -> FriendsFacade:
        return FriendsFacade(get_friend_ids=get_friend_ids)

from dishka import Provider, Scope, provide

from modules.feed.application.interactors.list_feed import ListFeedInteractor
from modules.feed.presentation.facade import FeedFacade


class FeedPresentationProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def feed_facade(self, list_feed: ListFeedInteractor) -> FeedFacade:
        return FeedFacade(list_feed=list_feed)

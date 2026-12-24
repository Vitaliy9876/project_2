from modules.feed.application.interactors.list_feed import (
    DEFAULT_FEED_LIMIT,
    FeedPostDTO,
    ListFeedDTO,
    ListFeedInteractor,
)

__all__ = ["FeedFacade", "FeedPostDTO"]


class FeedFacade:
    """Публичный интерфейс модуля ленты для других модулей."""

    def __init__(self, list_feed: ListFeedInteractor) -> None:
        self._list_feed = list_feed

    async def list_posts(
        self,
        *,
        limit: int = DEFAULT_FEED_LIMIT,
        friends_only: bool = False,
    ) -> list[FeedPostDTO]:
        return await self._list_feed.execute(ListFeedDTO(limit=limit, friends_only=friends_only))

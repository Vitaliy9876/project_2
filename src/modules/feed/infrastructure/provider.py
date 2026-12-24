from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncConnection

from core.database.transaction_manager import TransactionManager
from core.identity_provider import IdentityProvider
from modules.auth.presentation.facade import AuthFacade
from modules.feed.application.interactors.create_comment import CreateCommentInteractor
from modules.feed.application.interactors.create_post import CreatePostInteractor
from modules.feed.application.interactors.delete_comment import DeleteCommentInteractor
from modules.feed.application.interactors.delete_post import DeletePostInteractor
from modules.feed.application.interactors.like_post import LikePostInteractor
from modules.feed.application.interactors.list_comments import ListCommentsInteractor
from modules.feed.application.interactors.list_feed import ListFeedInteractor
from modules.feed.application.interactors.unlike_post import UnlikePostInteractor
from modules.feed.infrastructure.repositories import (
    PostCommentRepository,
    PostLikeRepository,
    PostRepository,
    SqlAlchemyPostCommentRepository,
    SqlAlchemyPostLikeRepository,
    SqlAlchemyPostRepository,
)
from modules.friends.presentation.facade import FriendsFacade


class FeedInfrastructureProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def post_repository(self, connection: AsyncConnection) -> PostRepository:
        return SqlAlchemyPostRepository(connection)

    @provide(scope=Scope.REQUEST)
    def post_like_repository(self, connection: AsyncConnection) -> PostLikeRepository:
        return SqlAlchemyPostLikeRepository(connection)

    @provide(scope=Scope.REQUEST)
    def post_comment_repository(self, connection: AsyncConnection) -> PostCommentRepository:
        return SqlAlchemyPostCommentRepository(connection)

    @provide(scope=Scope.REQUEST)
    def create_post_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> CreatePostInteractor:
        return CreatePostInteractor(
            identity_provider=identity_provider,
            posts=posts,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_feed_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        comments: PostCommentRepository,
        auth_facade: AuthFacade,
        friends_facade: FriendsFacade,
        transaction_manager: TransactionManager,
    ) -> ListFeedInteractor:
        return ListFeedInteractor(
            identity_provider=identity_provider,
            posts=posts,
            likes=likes,
            comments=comments,
            auth_facade=auth_facade,
            friends_facade=friends_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def delete_post_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        comments: PostCommentRepository,
        transaction_manager: TransactionManager,
    ) -> DeletePostInteractor:
        return DeletePostInteractor(
            identity_provider=identity_provider,
            posts=posts,
            likes=likes,
            comments=comments,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def like_post_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        transaction_manager: TransactionManager,
    ) -> LikePostInteractor:
        return LikePostInteractor(
            identity_provider=identity_provider,
            posts=posts,
            likes=likes,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def unlike_post_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        likes: PostLikeRepository,
        transaction_manager: TransactionManager,
    ) -> UnlikePostInteractor:
        return UnlikePostInteractor(
            identity_provider=identity_provider,
            posts=posts,
            likes=likes,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_comments_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        comments: PostCommentRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> ListCommentsInteractor:
        return ListCommentsInteractor(
            identity_provider=identity_provider,
            posts=posts,
            comments=comments,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def create_comment_interactor(
        self,
        identity_provider: IdentityProvider,
        posts: PostRepository,
        comments: PostCommentRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> CreateCommentInteractor:
        return CreateCommentInteractor(
            identity_provider=identity_provider,
            posts=posts,
            comments=comments,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def delete_comment_interactor(
        self,
        identity_provider: IdentityProvider,
        comments: PostCommentRepository,
        transaction_manager: TransactionManager,
    ) -> DeleteCommentInteractor:
        return DeleteCommentInteractor(
            identity_provider=identity_provider,
            comments=comments,
            transaction_manager=transaction_manager,
        )

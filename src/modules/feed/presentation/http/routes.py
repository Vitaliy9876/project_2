from datetime import datetime
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, Query, Response, status

from modules.feed.application.interactors.create_comment import (
    CreateCommentDTO,
    CreateCommentInteractor,
)
from modules.feed.application.interactors.create_post import (
    CreatePostDTO,
    CreatePostInteractor,
)
from modules.feed.application.interactors.delete_comment import (
    DeleteCommentDTO,
    DeleteCommentInteractor,
)
from modules.feed.application.interactors.delete_post import (
    DeletePostDTO,
    DeletePostInteractor,
)
from modules.feed.application.interactors.like_post import (
    LikePostDTO,
    LikePostInteractor,
)
from modules.feed.application.interactors.list_comments import (
    ListCommentsDTO,
    ListCommentsInteractor,
)
from modules.feed.application.interactors.list_feed import (
    DEFAULT_FEED_LIMIT,
    MAX_FEED_LIMIT,
    ListFeedDTO,
    ListFeedInteractor,
)
from modules.feed.application.interactors.unlike_post import (
    UnlikePostDTO,
    UnlikePostInteractor,
)
from modules.feed.presentation.http.schemas import (
    CommentListResponse,
    CommentResponse,
    CreateCommentRequest,
    CreatePostRequest,
    FeedAuthorResponse,
    FeedPostResponse,
    FeedResponse,
    PostLikeResponse,
)

router = APIRouter(prefix="/feed", tags=["feed"])


def _post_response(
    post_id: UUID,
    author_id: UUID,
    display_name: str,
    identity_type: str,
    text: str,
    created_at: datetime,
    *,
    avatar_url: str | None = None,
    likes_count: int = 0,
    comments_count: int = 0,
    liked_by_me: bool = False,
) -> FeedPostResponse:
    return FeedPostResponse(
        id=post_id,
        author=FeedAuthorResponse(
            id=author_id,
            display_name=display_name,
            identity_type=identity_type,
            avatar_url=avatar_url,
        ),
        text=text,
        created_at=created_at,
        likes_count=likes_count,
        comments_count=comments_count,
        liked_by_me=liked_by_me,
    )


def _comment_response(
    comment_id: UUID,
    post_id: UUID,
    author_id: UUID,
    display_name: str,
    identity_type: str,
    text: str,
    created_at: datetime,
    *,
    avatar_url: str | None = None,
) -> CommentResponse:
    return CommentResponse(
        id=comment_id,
        post_id=post_id,
        author=FeedAuthorResponse(
            id=author_id,
            display_name=display_name,
            identity_type=identity_type,
            avatar_url=avatar_url,
        ),
        text=text,
        created_at=created_at,
    )


@router.get(
    "",
    response_model=FeedResponse,
    summary="Лента записей (все пользователи или только друзья)",
)
@inject
async def list_feed(
    interactor: FromDishka[ListFeedInteractor],
    limit: int = Query(default=DEFAULT_FEED_LIMIT, ge=1, le=MAX_FEED_LIMIT),
    friends_only: bool = Query(default=False),
) -> FeedResponse:
    posts = await interactor.execute(ListFeedDTO(limit=limit, friends_only=friends_only))
    return FeedResponse(
        items=[
            _post_response(
                post_id=post.post_id,
                author_id=post.author_id,
                display_name=post.author_display_name,
                identity_type=post.author_identity_type,
                text=post.text,
                created_at=post.created_at,
                avatar_url=post.author_avatar_url,
                likes_count=post.likes_count,
                comments_count=post.comments_count,
                liked_by_me=post.liked_by_me,
            )
            for post in posts
        ]
    )


@router.post(
    "/posts",
    response_model=FeedPostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Опубликовать запись в ленте",
)
@inject
async def create_post(
    payload: CreatePostRequest,
    interactor: FromDishka[CreatePostInteractor],
) -> FeedPostResponse:
    result = await interactor.execute(CreatePostDTO(text=payload.text))
    return _post_response(
        post_id=result.post_id,
        author_id=result.author_id,
        display_name=result.author_display_name,
        identity_type=result.author_identity_type,
        text=result.text,
        created_at=result.created_at,
        avatar_url=result.author_avatar_url,
    )


@router.delete(
    "/posts/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить свою запись",
)
@inject
async def delete_post(
    post_id: UUID,
    interactor: FromDishka[DeletePostInteractor],
) -> Response:
    await interactor.execute(DeletePostDTO(post_id=post_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/posts/{post_id}/like",
    response_model=PostLikeResponse,
    summary="Поставить лайк записи",
)
@inject
async def like_post(
    post_id: UUID,
    interactor: FromDishka[LikePostInteractor],
) -> PostLikeResponse:
    result = await interactor.execute(LikePostDTO(post_id=post_id))
    return PostLikeResponse(
        post_id=result.post_id,
        likes_count=result.likes_count,
        liked_by_me=result.liked_by_me,
    )


@router.delete(
    "/posts/{post_id}/like",
    response_model=PostLikeResponse,
    summary="Убрать лайк с записи",
)
@inject
async def unlike_post(
    post_id: UUID,
    interactor: FromDishka[UnlikePostInteractor],
) -> PostLikeResponse:
    result = await interactor.execute(UnlikePostDTO(post_id=post_id))
    return PostLikeResponse(
        post_id=result.post_id,
        likes_count=result.likes_count,
        liked_by_me=result.liked_by_me,
    )


@router.get(
    "/posts/{post_id}/comments",
    response_model=CommentListResponse,
    summary="Комментарии к записи",
)
@inject
async def list_comments(
    post_id: UUID,
    interactor: FromDishka[ListCommentsInteractor],
) -> CommentListResponse:
    comments = await interactor.execute(ListCommentsDTO(post_id=post_id))
    return CommentListResponse(
        items=[
            _comment_response(
                comment_id=comment.comment_id,
                post_id=comment.post_id,
                author_id=comment.author_id,
                display_name=comment.author_display_name,
                identity_type=comment.author_identity_type,
                text=comment.text,
                created_at=comment.created_at,
                avatar_url=comment.author_avatar_url,
            )
            for comment in comments
        ]
    )


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить комментарий к записи",
)
@inject
async def create_comment(
    post_id: UUID,
    payload: CreateCommentRequest,
    interactor: FromDishka[CreateCommentInteractor],
) -> CommentResponse:
    result = await interactor.execute(CreateCommentDTO(post_id=post_id, text=payload.text))
    return _comment_response(
        comment_id=result.comment_id,
        post_id=result.post_id,
        author_id=result.author_id,
        display_name=result.author_display_name,
        identity_type=result.author_identity_type,
        text=result.text,
        created_at=result.created_at,
        avatar_url=result.author_avatar_url,
    )


@router.delete(
    "/posts/{post_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить свой комментарий",
)
@inject
async def delete_comment(
    post_id: UUID,
    comment_id: UUID,
    interactor: FromDishka[DeleteCommentInteractor],
) -> Response:
    await interactor.execute(DeleteCommentDTO(post_id=post_id, comment_id=comment_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from modules.feed.domain.entities import (
    COMMENT_TEXT_MAX_LENGTH,
    POST_TEXT_MAX_LENGTH,
    Post,
    PostComment,
    PostLike,
)
from modules.feed.domain.exceptions import (
    CommentAccessDeniedError,
    InvalidCommentTextError,
    InvalidPostTextError,
    PostAccessDeniedError,
)
from modules.friends.domain.entities import Friendship
from modules.friends.domain.exceptions import (
    CannotAddSelfError,
    FriendshipAccessDeniedError,
    FriendshipStateError,
)
from modules.friends.domain.value_objects import FriendshipStatus


def test_friendship_canonical_pair_and_accept_flow() -> None:
    requester_id = uuid4()
    addressee_id = uuid4()
    friendship = Friendship.create_request(
        requester_id=requester_id,
        addressee_id=addressee_id,
    )

    assert friendship.status is FriendshipStatus.PENDING
    assert friendship.requester_id == requester_id
    assert friendship.addressee_id == addressee_id
    assert friendship.user_low_id < friendship.user_high_id
    assert friendship.other_user_id(requester_id) == addressee_id
    assert friendship.other_user_id(addressee_id) == requester_id

    with pytest.raises(FriendshipAccessDeniedError):
        friendship.accept(requester_id)
    with pytest.raises(FriendshipStateError):
        friendship.ensure_can_be_removed_by(requester_id)

    friendship.accept(addressee_id)

    assert friendship.status is FriendshipStatus.ACCEPTED
    assert friendship.is_accepted
    assert friendship.updated_at >= friendship.created_at
    friendship.ensure_can_be_removed_by(addressee_id)

    with pytest.raises(FriendshipStateError):
        friendship.accept(addressee_id)


def test_friendship_rejects_self_request_and_wrong_actors() -> None:
    user_id = uuid4()
    with pytest.raises(CannotAddSelfError):
        Friendship.create_request(requester_id=user_id, addressee_id=user_id)

    requester_id = uuid4()
    addressee_id = uuid4()
    stranger_id = uuid4()
    friendship = Friendship.create_request(
        requester_id=requester_id,
        addressee_id=addressee_id,
    )

    with pytest.raises(FriendshipAccessDeniedError):
        friendship.ensure_can_be_cancelled_by(addressee_id)
    with pytest.raises(FriendshipAccessDeniedError):
        friendship.ensure_can_be_declined_by(stranger_id)
    with pytest.raises(FriendshipAccessDeniedError):
        friendship.other_user_id(stranger_id)

    friendship.ensure_can_be_declined_by(addressee_id)
    friendship.ensure_can_be_cancelled_by(requester_id)


def test_post_creation_normalizes_text_and_checks_length() -> None:
    author_id = uuid4()
    now = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)

    post = Post.create(author_id=author_id, text="  Первая запись  ", now=now)

    assert post.author_id == author_id
    assert post.text == "Первая запись"
    assert post.created_at == now

    with pytest.raises(InvalidPostTextError):
        Post.create(author_id=author_id, text="   ")
    with pytest.raises(InvalidPostTextError):
        Post.create(author_id=author_id, text="x" * (POST_TEXT_MAX_LENGTH + 1))


def test_post_delete_permission_checked_by_domain() -> None:
    post = Post.create(author_id=uuid4(), text="Текст")

    with pytest.raises(PostAccessDeniedError):
        post.ensure_can_be_deleted_by(uuid4())

    post.ensure_can_be_deleted_by(post.author_id)


def test_post_like_and_comment_creation() -> None:
    post_id = uuid4()
    user_id = uuid4()
    now = datetime(2026, 12, 23, 12, 30, tzinfo=UTC)

    like = PostLike.create(post_id=post_id, user_id=user_id, now=now)
    assert like.post_id == post_id
    assert like.user_id == user_id
    assert like.created_at == now

    comment = PostComment.create(
        post_id=post_id,
        author_id=user_id,
        text="  Отличная запись!  ",
        now=now,
    )
    assert comment.post_id == post_id
    assert comment.author_id == user_id
    assert comment.text == "Отличная запись!"
    assert comment.created_at == now

    with pytest.raises(InvalidCommentTextError):
        PostComment.create(post_id=post_id, author_id=user_id, text="   ")
    with pytest.raises(InvalidCommentTextError):
        PostComment.create(
            post_id=post_id,
            author_id=user_id,
            text="x" * (COMMENT_TEXT_MAX_LENGTH + 1),
        )

    with pytest.raises(CommentAccessDeniedError):
        comment.ensure_can_be_deleted_by(uuid4())

    comment.ensure_can_be_deleted_by(comment.author_id)

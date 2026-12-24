from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Table,
    Text,
    Uuid,
    func,
)

from core.database import metadata

DATABASE_SCHEMA = "feed"

POSTS_TABLE = Table(
    "posts",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "author_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_feed_posts_author_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("text", Text, nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "length(text) >= 1 AND length(text) <= 1000",
        name="ck_feed_posts_text_length",
    ),
    Index("ix_feed_posts_author_id_created_at", "author_id", "created_at"),
    Index("ix_feed_posts_created_at", "created_at"),
    schema=DATABASE_SCHEMA,
)

POST_LIKES_TABLE = Table(
    "post_likes",
    metadata,
    Column(
        "post_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "feed.posts.id",
            name="fk_feed_post_likes_post_id_posts",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
    Column(
        "user_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_feed_post_likes_user_id_users",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Index("ix_feed_post_likes_user_id", "user_id"),
    schema=DATABASE_SCHEMA,
)

POST_COMMENTS_TABLE = Table(
    "post_comments",
    metadata,
    Column("id", Uuid(as_uuid=True), primary_key=True),
    Column(
        "post_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "feed.posts.id",
            name="fk_feed_post_comments_post_id_posts",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column(
        "author_id",
        Uuid(as_uuid=True),
        ForeignKey(
            "auth.users.id",
            name="fk_feed_post_comments_author_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    ),
    Column("text", Text, nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "length(text) >= 1 AND length(text) <= 1000",
        name="ck_feed_post_comments_text_length",
    ),
    Index("ix_feed_post_comments_post_id_created_at", "post_id", "created_at"),
    Index("ix_feed_post_comments_author_id", "author_id"),
    schema=DATABASE_SCHEMA,
)

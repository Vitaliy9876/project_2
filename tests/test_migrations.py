from pathlib import Path

from alembic import command
from alembic.config import Config

from core.config import get_settings

ROOT = Path(__file__).resolve().parents[1]


def test_migrations_offline_sql_create_auth_friends_and_feed_schemas(monkeypatch, capsys) -> None:
    monkeypatch.setenv(
        "VK20_DATABASE_URL",
        "postgresql+psycopg://vk20:vk20@localhost:5432/vk20",
    )
    get_settings.cache_clear()
    try:
        config = Config(str(ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(ROOT / "alembic"))
        command.upgrade(config, "head", sql=True)
    finally:
        get_settings.cache_clear()

    sql = capsys.readouterr().out
    assert "CREATE SCHEMA IF NOT EXISTS auth" in sql
    assert "CREATE TABLE auth.users" in sql
    assert "CREATE TABLE auth.identity" in sql
    assert "CREATE TABLE auth.credential" in sql
    assert "CREATE TABLE auth.sessions" in sql
    assert "ALTER TABLE auth.users ADD COLUMN display_name VARCHAR(80)" in sql
    assert "ALTER TABLE auth.users ADD COLUMN avatar_url VARCHAR(255)" in sql
    assert "uq_auth_identity_type_identifier" in sql
    assert "uq_auth_credential_user_id_type" in sql
    assert "uq_auth_sessions_token_hash" in sql
    assert "ON DELETE CASCADE" in sql

    assert "CREATE SCHEMA IF NOT EXISTS friends" in sql
    assert "CREATE TABLE friends.friendships" in sql
    assert "uq_friends_friendships_pair" in sql
    assert "ck_friends_friendships_order" in sql
    assert "ck_friends_friendships_requester" in sql
    assert "ck_friends_friendships_status" in sql
    assert "fk_friends_friendships_user_low_id_users" in sql
    assert "fk_friends_friendships_user_high_id_users" in sql
    assert "fk_friends_friendships_requester_id_users" in sql
    assert "ix_friends_friendships_user_low_id" in sql
    assert "ix_friends_friendships_user_high_id" in sql

    assert "CREATE SCHEMA IF NOT EXISTS feed" in sql
    assert "CREATE TABLE feed.posts" in sql
    assert "fk_feed_posts_author_id_users" in sql
    assert "ck_feed_posts_text_length" in sql
    assert "ix_feed_posts_created_at" in sql
    assert "ix_feed_posts_author_id_created_at" in sql
    assert "CREATE TABLE feed.post_likes" in sql
    assert "CREATE TABLE feed.post_comments" in sql
    assert "fk_feed_post_likes_post_id_posts" in sql
    assert "fk_feed_post_likes_user_id_users" in sql
    assert "ix_feed_post_likes_user_id" in sql
    assert "fk_feed_post_comments_post_id_posts" in sql
    assert "fk_feed_post_comments_author_id_users" in sql
    assert "ck_feed_post_comments_text_length" in sql
    assert "ix_feed_post_comments_post_id_created_at" in sql
    assert "ix_feed_post_comments_author_id" in sql

    assert "CREATE SCHEMA IF NOT EXISTS chats" in sql
    assert "CREATE TABLE chats.chats" in sql
    assert "CREATE TABLE chats.chat_members" in sql
    assert "CREATE TABLE chats.messages" in sql
    assert "uq_chats_chats_direct_pair" in sql
    assert "ck_chats_chats_kind" in sql
    assert "ck_chats_chats_shape" in sql
    assert "fk_chats_chats_owner_id_users" in sql
    assert "fk_chats_chats_direct_user_low_id_users" in sql
    assert "fk_chats_chats_direct_user_high_id_users" in sql
    assert "ix_chats_chats_updated_at" in sql
    assert "fk_chats_chat_members_chat_id_chats" in sql
    assert "fk_chats_chat_members_user_id_users" in sql
    assert "ix_chats_chat_members_user_id" in sql
    assert "fk_chats_messages_chat_id_chats" in sql
    assert "fk_chats_messages_sender_id_users" in sql
    assert "ck_chats_messages_text_length" in sql
    assert "ix_chats_messages_chat_id_created_at" in sql
    assert "ix_chats_messages_sender_id" in sql

from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app

PASSWORD = "correct-horse-battery"


def _create_test_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-reactions-test.db").as_posix()
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{db_path}",
        cors_origins=["http://localhost:3000"],
        session_ttl_days=7,
        media_dir=tmp_path / "media",
        seed_demo=False,
    )
    return TestClient(create_app(settings=settings))


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_login(
    client: TestClient,
    *,
    identity_type: str,
    identifier: str,
) -> tuple[str, str]:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "identity_type": identity_type,
            "identifier": identifier,
            "password": PASSWORD,
        },
    )
    assert register.status_code == 201, register.text
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    return register.json()["user_id"], login.json()["access_token"]


def _create_post(client: TestClient, headers: dict[str, str], text: str) -> str:
    response = client.post("/api/v1/feed/posts", json={"text": text}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_likes_are_idempotent_and_personalized(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        _, alice_token = _register_and_login(
            client, identity_type="email", identifier="alice@university.ru"
        )
        _, bob_token = _register_and_login(
            client, identity_type="username", identifier="bob_student"
        )
        _, charlie_token = _register_and_login(
            client, identity_type="email", identifier="charlie@university.ru"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)

        post_id = _create_post(client, alice, "Запись для лайков")

        assert client.post(f"/api/v1/feed/posts/{post_id}/like").status_code == 401
        assert client.delete(f"/api/v1/feed/posts/{post_id}/like").status_code == 401
        assert client.post(f"/api/v1/feed/posts/{uuid4()}/like", headers=bob).status_code == 404

        liked_by_bob = client.post(f"/api/v1/feed/posts/{post_id}/like", headers=bob)
        assert liked_by_bob.status_code == 200, liked_by_bob.text
        assert liked_by_bob.json() == {
            "post_id": post_id,
            "likes_count": 1,
            "liked_by_me": True,
        }

        # Повторный лайк не создаёт дубль.
        repeated = client.post(f"/api/v1/feed/posts/{post_id}/like", headers=bob)
        assert repeated.status_code == 200
        assert repeated.json()["likes_count"] == 1
        assert repeated.json()["liked_by_me"] is True

        liked_by_alice = client.post(f"/api/v1/feed/posts/{post_id}/like", headers=alice)
        assert liked_by_alice.status_code == 200
        assert liked_by_alice.json()["likes_count"] == 2

        def feed_item(token: str) -> dict:
            response = client.get("/api/v1/feed", headers=_auth_header(token))
            assert response.status_code == 200
            return next(item for item in response.json()["items"] if item["id"] == post_id)

        bob_view = feed_item(bob_token)
        assert bob_view["likes_count"] == 2
        assert bob_view["comments_count"] == 0
        assert bob_view["liked_by_me"] is True

        alice_view = feed_item(alice_token)
        assert alice_view["likes_count"] == 2
        assert alice_view["liked_by_me"] is True

        charlie_view = feed_item(charlie_token)
        assert charlie_view["likes_count"] == 2
        assert charlie_view["liked_by_me"] is False

        unliked = client.delete(f"/api/v1/feed/posts/{post_id}/like", headers=bob)
        assert unliked.status_code == 200
        assert unliked.json() == {
            "post_id": post_id,
            "likes_count": 1,
            "liked_by_me": False,
        }

        repeated_unlike = client.delete(f"/api/v1/feed/posts/{post_id}/like", headers=bob)
        assert repeated_unlike.status_code == 200
        assert repeated_unlike.json()["likes_count"] == 1

        assert feed_item(bob_token)["liked_by_me"] is False
        assert feed_item(alice_token)["liked_by_me"] is True
        assert client.delete(f"/api/v1/feed/posts/{uuid4()}/like", headers=bob).status_code == 404


def test_comments_create_list_delete_and_permissions(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client, identity_type="email", identifier="alice@university.ru"
        )
        bob_id, bob_token = _register_and_login(
            client, identity_type="username", identifier="bob_student"
        )
        _, charlie_token = _register_and_login(
            client, identity_type="email", identifier="charlie@university.ru"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)
        charlie = _auth_header(charlie_token)

        post_id = _create_post(client, alice, "Запись для комментариев")

        assert client.get(f"/api/v1/feed/posts/{post_id}/comments").status_code == 401
        assert (
            client.post(
                f"/api/v1/feed/posts/{post_id}/comments",
                json={"text": "Комментарий"},
            ).status_code
            == 401
        )
        assert (
            client.get(f"/api/v1/feed/posts/{uuid4()}/comments", headers=alice).status_code == 404
        )
        assert (
            client.post(
                f"/api/v1/feed/posts/{uuid4()}/comments",
                json={"text": "Комментарий"},
                headers=alice,
            ).status_code
            == 404
        )

        # Валидация текста.
        empty_comment = client.post(
            f"/api/v1/feed/posts/{post_id}/comments", json={"text": ""}, headers=alice
        )
        assert empty_comment.status_code == 422

        spaces_comment = client.post(
            f"/api/v1/feed/posts/{post_id}/comments", json={"text": "   "}, headers=alice
        )
        assert spaces_comment.status_code == 422
        assert spaces_comment.json()["detail"] == (
            "Комментарий должен содержать от 1 до 1000 символов"
        )

        long_comment = client.post(
            f"/api/v1/feed/posts/{post_id}/comments",
            json={"text": "x" * 1001},
            headers=alice,
        )
        assert long_comment.status_code == 422

        # Создание комментариев.
        first = client.post(
            f"/api/v1/feed/posts/{post_id}/comments",
            json={"text": "  Первый комментарий  "},
            headers=bob,
        )
        assert first.status_code == 201, first.text
        first_body = first.json()
        assert first_body["post_id"] == post_id
        assert first_body["text"] == "Первый комментарий"
        assert first_body["author"] == {
            "id": bob_id,
            "display_name": "bob_student",
            "identity_type": "username",
            "avatar_url": None,
        }
        first_comment_id = first_body["id"]

        second = client.post(
            f"/api/v1/feed/posts/{post_id}/comments",
            json={"text": "Спасибо!"},
            headers=alice,
        )
        assert second.status_code == 201
        second_comment_id = second.json()["id"]

        listed = client.get(f"/api/v1/feed/posts/{post_id}/comments", headers=charlie)
        assert listed.status_code == 200
        items = listed.json()["items"]
        assert [item["id"] for item in items] == [first_comment_id, second_comment_id]
        assert [item["text"] for item in items] == ["Первый комментарий", "Спасибо!"]
        assert items[1]["author"]["id"] == alice_id

        feed = client.get("/api/v1/feed", headers=charlie)
        feed_post = next(item for item in feed.json()["items"] if item["id"] == post_id)
        assert feed_post["comments_count"] == 2
        assert feed_post["likes_count"] == 0

        # Удалить чужой комментарий нельзя.
        foreign_delete = client.delete(
            f"/api/v1/feed/posts/{post_id}/comments/{first_comment_id}",
            headers=alice,
        )
        assert foreign_delete.status_code == 403
        assert foreign_delete.json()["detail"] == "Удалить комментарий может только его автор"

        missing_comment = client.delete(
            f"/api/v1/feed/posts/{post_id}/comments/{uuid4()}",
            headers=bob,
        )
        assert missing_comment.status_code == 404
        assert missing_comment.json()["detail"] == "Комментарий не найден"

        wrong_post = client.delete(
            f"/api/v1/feed/posts/{uuid4()}/comments/{first_comment_id}",
            headers=bob,
        )
        assert wrong_post.status_code == 404

        deleted = client.delete(
            f"/api/v1/feed/posts/{post_id}/comments/{first_comment_id}",
            headers=bob,
        )
        assert deleted.status_code == 204
        remaining = client.get(f"/api/v1/feed/posts/{post_id}/comments", headers=bob)
        assert [item["id"] for item in remaining.json()["items"]] == [second_comment_id]

        feed_after = client.get("/api/v1/feed", headers=bob)
        feed_post_after = next(item for item in feed_after.json()["items"] if item["id"] == post_id)
        assert feed_post_after["comments_count"] == 1

        # Удаление записи убирает её лайки и комментарии.
        assert client.post(f"/api/v1/feed/posts/{post_id}/like", headers=bob).status_code == 200
        assert client.delete(f"/api/v1/feed/posts/{post_id}", headers=alice).status_code == 204
        assert client.get(f"/api/v1/feed/posts/{post_id}/comments", headers=bob).status_code == 404
        assert client.post(f"/api/v1/feed/posts/{post_id}/like", headers=bob).status_code == 404


def test_public_profile_and_friendship_status(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client, identity_type="email", identifier="alice@university.ru"
        )
        bob_id, bob_token = _register_and_login(
            client, identity_type="username", identifier="bob_student"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)

        # --- Публичный профиль ---
        assert client.get(f"/api/v1/auth/users/{bob_id}").status_code == 401

        unknown_profile = client.get(f"/api/v1/auth/users/{uuid4()}", headers=alice)
        assert unknown_profile.status_code == 404
        assert unknown_profile.json()["detail"] == "Пользователь не найден"

        profile = client.get(f"/api/v1/auth/users/{bob_id}", headers=alice)
        assert profile.status_code == 200, profile.text
        profile_body = profile.json()
        assert profile_body["user_id"] == bob_id
        assert profile_body["display_name"] == "bob_student"
        assert profile_body["identity_type"] == "username"
        assert profile_body["status"] == "active"
        assert profile_body["created_at"]

        own_profile = client.get(f"/api/v1/auth/users/{alice_id}", headers=alice)
        assert own_profile.status_code == 200
        assert own_profile.json()["display_name"] == "alice@university.ru"

        # --- Статус дружбы ---
        assert client.get(f"/api/v1/friends/status/{bob_id}").status_code == 401

        self_status = client.get(f"/api/v1/friends/status/{alice_id}", headers=alice)
        assert self_status.status_code == 200
        assert self_status.json() == {
            "user_id": alice_id,
            "status": "self",
            "friendship_id": None,
            "since": None,
        }

        unknown_status = client.get(f"/api/v1/friends/status/{uuid4()}", headers=alice)
        assert unknown_status.status_code == 404

        none_status = client.get(f"/api/v1/friends/status/{bob_id}", headers=alice)
        assert none_status.status_code == 200
        assert none_status.json()["status"] == "none"
        assert none_status.json()["friendship_id"] is None

        sent = client.post("/api/v1/friends/requests", json={"user_id": bob_id}, headers=alice)
        assert sent.status_code == 201
        friendship_id = sent.json()["id"]

        alice_outgoing = client.get(f"/api/v1/friends/status/{bob_id}", headers=alice)
        assert alice_outgoing.status_code == 200
        assert alice_outgoing.json()["status"] == "outgoing_pending"
        assert alice_outgoing.json()["friendship_id"] == friendship_id
        assert alice_outgoing.json()["since"] is not None

        bob_incoming = client.get(f"/api/v1/friends/status/{alice_id}", headers=bob)
        assert bob_incoming.status_code == 200
        assert bob_incoming.json()["status"] == "incoming_pending"
        assert bob_incoming.json()["friendship_id"] == friendship_id

        accepted = client.post(f"/api/v1/friends/requests/{friendship_id}/accept", headers=bob)
        assert accepted.status_code == 200

        for headers, target_id in ((alice, bob_id), (bob, alice_id)):
            friends_status = client.get(f"/api/v1/friends/status/{target_id}", headers=headers)
            assert friends_status.status_code == 200
            assert friends_status.json()["status"] == "friends"
            assert friends_status.json()["friendship_id"] == friendship_id
            assert friends_status.json()["since"] is not None

        assert client.delete(f"/api/v1/friends/{alice_id}", headers=bob).status_code == 204
        after_remove = client.get(f"/api/v1/friends/status/{bob_id}", headers=alice)
        assert after_remove.status_code == 200
        assert after_remove.json()["status"] == "none"

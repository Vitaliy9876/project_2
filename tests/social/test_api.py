from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app

PASSWORD = "correct-horse-battery"


def _create_test_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-social-test.db").as_posix()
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


def test_search_and_friends_flow(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client, identity_type="email", identifier="alice@university.ru"
        )
        bob_id, bob_token = _register_and_login(
            client, identity_type="username", identifier="bob_student"
        )
        charlie_id, charlie_token = _register_and_login(
            client, identity_type="email", identifier="charlie@university.ru"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)
        charlie = _auth_header(charlie_token)

        # --- Поиск пользователей ---
        unauthorized_search = client.get("/api/v1/auth/users/search", params={"q": "bob"})
        assert unauthorized_search.status_code == 401

        search = client.get("/api/v1/auth/users/search", params={"q": "BOB"}, headers=alice)
        assert search.status_code == 200
        assert search.json()["items"] == [
            {
                "user_id": bob_id,
                "display_name": "bob_student",
                "identity_type": "username",
                "avatar_url": None,
            }
        ]

        self_search = client.get("/api/v1/auth/users/search", params={"q": "alice"}, headers=alice)
        assert self_search.status_code == 200
        assert self_search.json()["items"] == []

        empty_search = client.get("/api/v1/auth/users/search", params={"q": "   "}, headers=alice)
        assert empty_search.status_code == 422
        assert "от 1 до 100" in empty_search.json()["detail"]

        # --- Отправка заявки ---
        self_request = client.post(
            "/api/v1/friends/requests", json={"user_id": alice_id}, headers=alice
        )
        assert self_request.status_code == 422
        assert self_request.json()["detail"] == "Нельзя добавить в друзья самого себя"

        unknown_request = client.post(
            "/api/v1/friends/requests", json={"user_id": str(uuid4())}, headers=alice
        )
        assert unknown_request.status_code == 404
        assert unknown_request.json()["detail"] == "Пользователь не найден"

        sent = client.post("/api/v1/friends/requests", json={"user_id": bob_id}, headers=alice)
        assert sent.status_code == 201, sent.text
        sent_body = sent.json()
        assert sent_body["status"] == "pending"
        assert sent_body["user"] == {
            "user_id": bob_id,
            "display_name": "bob_student",
            "identity_type": "username",
            "avatar_url": None,
        }
        request_id = sent_body["id"]

        duplicate = client.post("/api/v1/friends/requests", json={"user_id": bob_id}, headers=alice)
        assert duplicate.status_code == 409
        assert duplicate.json()["detail"] == "Заявка уже отправлена"

        reverse = client.post("/api/v1/friends/requests", json={"user_id": alice_id}, headers=bob)
        assert reverse.status_code == 409
        assert "уже отправил вам заявку" in reverse.json()["detail"]

        # --- Списки заявок ---
        alice_outgoing = client.get("/api/v1/friends/requests/outgoing", headers=alice)
        assert alice_outgoing.status_code == 200
        assert [item["id"] for item in alice_outgoing.json()["items"]] == [request_id]
        assert alice_outgoing.json()["items"][0]["user"]["user_id"] == bob_id

        bob_incoming = client.get("/api/v1/friends/requests/incoming", headers=bob)
        assert bob_incoming.status_code == 200
        assert [item["id"] for item in bob_incoming.json()["items"]] == [request_id]
        assert bob_incoming.json()["items"][0]["user"] == {
            "user_id": alice_id,
            "display_name": "alice@university.ru",
            "identity_type": "email",
            "avatar_url": None,
        }

        assert client.get("/api/v1/friends", headers=alice).json()["items"] == []

        # --- Чужие действия с заявкой запрещены ---
        alice_accept = client.post(f"/api/v1/friends/requests/{request_id}/accept", headers=alice)
        assert alice_accept.status_code == 403

        alice_decline = client.post(f"/api/v1/friends/requests/{request_id}/decline", headers=alice)
        assert alice_decline.status_code == 403

        charlie_cancel = client.delete(f"/api/v1/friends/requests/{request_id}", headers=charlie)
        assert charlie_cancel.status_code == 403

        unknown_accept = client.post(f"/api/v1/friends/requests/{uuid4()}/accept", headers=bob)
        assert unknown_accept.status_code == 404

        # --- Принятие заявки ---
        accepted = client.post(f"/api/v1/friends/requests/{request_id}/accept", headers=bob)
        assert accepted.status_code == 200, accepted.text
        accepted_body = accepted.json()
        assert accepted_body["friendship_id"] == request_id
        assert accepted_body["user"]["user_id"] == alice_id
        assert accepted_body["user"]["display_name"] == "alice@university.ru"

        for token, friend_id, name in (
            (alice_token, bob_id, "bob_student"),
            (bob_token, alice_id, "alice@university.ru"),
        ):
            friends = client.get("/api/v1/friends", headers=_auth_header(token))
            assert friends.status_code == 200
            items = friends.json()["items"]
            assert len(items) == 1
            assert items[0]["friendship_id"] == request_id
            assert items[0]["user"] == {
                "user_id": friend_id,
                "display_name": name,
                "identity_type": ("username" if friend_id == bob_id else "email"),
                "avatar_url": None,
            }

        assert client.get("/api/v1/friends/requests/incoming", headers=bob).json()["items"] == []
        assert client.get("/api/v1/friends/requests/outgoing", headers=alice).json()["items"] == []

        again = client.post("/api/v1/friends/requests", json={"user_id": bob_id}, headers=alice)
        assert again.status_code == 409
        assert again.json()["detail"] == "Вы уже друзья"

        # --- Удаление из друзей ---
        stranger_remove = client.delete(f"/api/v1/friends/{alice_id}", headers=charlie)
        assert stranger_remove.status_code == 404

        removed = client.delete(f"/api/v1/friends/{alice_id}", headers=bob)
        assert removed.status_code == 204
        assert client.get("/api/v1/friends", headers=bob).json()["items"] == []
        assert client.get("/api/v1/friends", headers=alice).json()["items"] == []

        # --- Отмена исходящей и отклонение входящей ---
        sent_again = client.post(
            "/api/v1/friends/requests", json={"user_id": charlie_id}, headers=alice
        )
        assert sent_again.status_code == 201
        second_request_id = sent_again.json()["id"]

        cancelled = client.delete(f"/api/v1/friends/requests/{second_request_id}", headers=alice)
        assert cancelled.status_code == 204
        assert (
            client.get("/api/v1/friends/requests/incoming", headers=charlie).json()["items"] == []
        )

        sent_third = client.post(
            "/api/v1/friends/requests", json={"user_id": charlie_id}, headers=alice
        )
        assert sent_third.status_code == 201
        third_request_id = sent_third.json()["id"]

        declined = client.post(
            f"/api/v1/friends/requests/{third_request_id}/decline", headers=charlie
        )
        assert declined.status_code == 204
        assert client.get("/api/v1/friends/requests/outgoing", headers=alice).json()["items"] == []


def test_feed_create_list_friends_filter_and_delete(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client, identity_type="email", identifier="alice@university.ru"
        )
        bob_id, bob_token = _register_and_login(
            client, identity_type="username", identifier="bob_student"
        )
        charlie_id, charlie_token = _register_and_login(
            client, identity_type="email", identifier="charlie@university.ru"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)
        charlie = _auth_header(charlie_token)

        # --- Без авторизации лента недоступна ---
        assert client.get("/api/v1/feed").status_code == 401
        assert client.post("/api/v1/feed/posts", json={"text": "Привет"}).status_code == 401

        # --- Валидация текста ---
        empty_post = client.post("/api/v1/feed/posts", json={"text": ""}, headers=alice)
        assert empty_post.status_code == 422

        spaces_post = client.post("/api/v1/feed/posts", json={"text": "   "}, headers=alice)
        assert spaces_post.status_code == 422
        assert "от 1 до 1000" in spaces_post.json()["detail"]

        long_post = client.post("/api/v1/feed/posts", json={"text": "x" * 1001}, headers=alice)
        assert long_post.status_code == 422

        # --- Публикация записей ---
        alice_post = client.post(
            "/api/v1/feed/posts", json={"text": "  Первая запись Алисы  "}, headers=alice
        )
        assert alice_post.status_code == 201, alice_post.text
        alice_post_body = alice_post.json()
        assert alice_post_body["text"] == "Первая запись Алисы"
        assert alice_post_body["author"] == {
            "id": alice_id,
            "display_name": "alice@university.ru",
            "identity_type": "email",
            "avatar_url": None,
        }
        alice_post_id = alice_post_body["id"]

        bob_post = client.post("/api/v1/feed/posts", json={"text": "Запись Боба"}, headers=bob)
        assert bob_post.status_code == 201
        bob_post_id = bob_post.json()["id"]

        charlie_post = client.post(
            "/api/v1/feed/posts", json={"text": "Запись Чарли"}, headers=charlie
        )
        assert charlie_post.status_code == 201
        charlie_post_id = charlie_post.json()["id"]

        feed = client.get("/api/v1/feed", headers=alice)
        assert feed.status_code == 200
        items = feed.json()["items"]
        assert {item["id"] for item in items} == {
            alice_post_id,
            bob_post_id,
            charlie_post_id,
        }

        limited = client.get("/api/v1/feed", params={"limit": 2}, headers=alice)
        assert limited.status_code == 200
        assert len(limited.json()["items"]) == 2

        # --- Лента «только друзья»: пока друзей нет, видны только свои записи ---
        friends_feed_empty = client.get(
            "/api/v1/feed", params={"friends_only": "true"}, headers=alice
        )
        assert friends_feed_empty.status_code == 200
        assert [item["id"] for item in friends_feed_empty.json()["items"]] == [alice_post_id]

        # --- Делаем Алису и Боба друзьями ---
        request = client.post("/api/v1/friends/requests", json={"user_id": bob_id}, headers=alice)
        assert request.status_code == 201
        accept = client.post(f"/api/v1/friends/requests/{request.json()['id']}/accept", headers=bob)
        assert accept.status_code == 200

        friends_feed = client.get("/api/v1/feed", params={"friends_only": "true"}, headers=alice)
        assert friends_feed.status_code == 200
        friends_items = friends_feed.json()["items"]
        assert {item["id"] for item in friends_items} == {alice_post_id, bob_post_id}
        assert next(item for item in friends_items if item["id"] == bob_post_id)["author"] == {
            "id": bob_id,
            "display_name": "bob_student",
            "identity_type": "username",
            "avatar_url": None,
        }

        # Для Боба его лента друзей тоже включает Алису.
        bob_friends_feed = client.get("/api/v1/feed", params={"friends_only": "true"}, headers=bob)
        assert {item["id"] for item in bob_friends_feed.json()["items"]} == {
            alice_post_id,
            bob_post_id,
        }

        # --- Удаление записи ---
        foreign_delete = client.delete(f"/api/v1/feed/posts/{alice_post_id}", headers=bob)
        assert foreign_delete.status_code == 403
        assert foreign_delete.json()["detail"] == "Удалить запись может только её автор"

        missing_delete = client.delete(f"/api/v1/feed/posts/{uuid4()}", headers=alice)
        assert missing_delete.status_code == 404
        assert missing_delete.json()["detail"] == "Запись не найдена"

        deleted = client.delete(f"/api/v1/feed/posts/{alice_post_id}", headers=alice)
        assert deleted.status_code == 204

        after_delete = client.get("/api/v1/feed", headers=bob)
        assert {item["id"] for item in after_delete.json()["items"]} == {
            bob_post_id,
            charlie_post_id,
        }

        # --- После удаления из друзей чужая запись пропадает из ленты друзей ---
        removed = client.delete(f"/api/v1/friends/{alice_id}", headers=bob)
        assert removed.status_code == 204
        alice_friends_feed = client.get(
            "/api/v1/feed", params={"friends_only": "true"}, headers=alice
        )
        assert alice_friends_feed.json()["items"] == []

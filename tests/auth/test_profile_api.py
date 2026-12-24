from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app

PASSWORD = "correct-horse-battery"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 128
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 128
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 128


def _create_test_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-profile-test.db").as_posix()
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
    display_name: str | None = None,
) -> tuple[str, str]:
    payload: dict[str, object] = {
        "identity_type": identity_type,
        "identifier": identifier,
        "password": PASSWORD,
    }
    if display_name is not None:
        payload["display_name"] = display_name
    register = client.post("/api/v1/auth/register", json=payload)
    assert register.status_code == 201, register.text
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    return register.json()["user_id"], login.json()["access_token"]


def _upload_avatar(
    client: TestClient,
    headers: dict[str, str],
    content: bytes,
    content_type: str,
) -> object:
    return client.post(
        "/api/v1/auth/me/avatar",
        content=content,
        headers={**headers, "Content-Type": content_type},
    )


def test_avatar_upload_replace_delete_and_visibility(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client,
            identity_type="username",
            identifier="alice_student",
            display_name="Алиса Студентова",
        )
        _, bob_token = _register_and_login(
            client,
            identity_type="username",
            identifier="bob_student",
            display_name="Борис Студентов",
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)

        # Без авторизации фото не загрузить и не удалить.
        assert _upload_avatar(client, {}, PNG_BYTES, "image/png").status_code == 401
        assert client.delete("/api/v1/auth/me/avatar").status_code == 401

        me = client.get("/api/v1/auth/me", headers=alice)
        assert me.status_code == 200
        assert me.json()["display_name"] == "Алиса Студентова"
        assert me.json()["avatar_url"] is None

        # Валидация файла.
        empty = _upload_avatar(client, alice, b"", "image/png")
        assert empty.status_code == 422
        assert "пустой" in empty.json()["detail"]

        wrong_format = _upload_avatar(client, alice, b"not an image at all", "image/png")
        assert wrong_format.status_code == 422
        assert wrong_format.json()["detail"] == "Поддерживаются фото в формате JPG, PNG или WebP"

        too_big = _upload_avatar(
            client, alice, PNG_BYTES + b"\x00" * (5 * 1024 * 1024), "image/png"
        )
        assert too_big.status_code == 422
        assert too_big.json()["detail"] == "Фото слишком большое — максимальный размер 5 МБ"

        # Загрузка PNG.
        uploaded = _upload_avatar(client, alice, PNG_BYTES, "image/png")
        assert uploaded.status_code == 200, uploaded.text
        first_url = uploaded.json()["avatar_url"]
        assert first_url.startswith("/media/avatars/")
        assert first_url.endswith(".png")
        served = client.get(first_url)
        assert served.status_code == 200
        assert served.content == PNG_BYTES

        me = client.get("/api/v1/auth/me", headers=alice)
        assert me.json()["avatar_url"] == first_url
        profile = client.get(f"/api/v1/auth/users/{alice_id}", headers=bob)
        assert profile.status_code == 200
        assert profile.json()["avatar_url"] == first_url
        assert profile.json()["display_name"] == "Алиса Студентова"

        # Фото видно в поиске, ленте, комментариях, друзьях и чатах.
        search = client.get("/api/v1/auth/users/search", params={"q": "алиса"}, headers=bob)
        assert search.status_code == 200
        assert search.json()["items"][0]["avatar_url"] == first_url
        assert search.json()["items"][0]["display_name"] == "Алиса Студентова"

        post = client.post("/api/v1/feed/posts", json={"text": "Запись с фото"}, headers=alice)
        assert post.status_code == 201, post.text
        assert post.json()["author"]["avatar_url"] == first_url
        post_id = post.json()["id"]

        comment = client.post(
            f"/api/v1/feed/posts/{post_id}/comments",
            json={"text": "Комментарий с фото"},
            headers=alice,
        )
        assert comment.status_code == 201
        assert comment.json()["author"]["avatar_url"] == first_url
        feed = client.get("/api/v1/feed", headers=bob)
        feed_item = next(item for item in feed.json()["items"] if item["id"] == post_id)
        assert feed_item["author"]["avatar_url"] == first_url

        friend_request = client.post(
            "/api/v1/friends/requests", json={"user_id": alice_id}, headers=bob
        )
        assert friend_request.status_code == 201, friend_request.text
        assert friend_request.json()["user"]["avatar_url"] == first_url
        assert friend_request.json()["user"]["display_name"] == "Алиса Студентова"

        direct = client.post("/api/v1/chats/direct", json={"user_id": alice_id}, headers=bob)
        assert direct.status_code == 200, direct.text
        members = {member["user_id"]: member for member in direct.json()["members"]}
        assert members[alice_id]["avatar_url"] == first_url
        chat_id = direct.json()["id"]
        message = client.post(
            f"/api/v1/chats/{chat_id}/messages",
            json={"text": "Привет!"},
            headers=alice,
        )
        assert message.status_code == 201
        assert message.json()["sender"]["avatar_url"] == first_url

        # Замена фото: старое файло удаляется, новое доступно.
        replaced = _upload_avatar(client, alice, WEBP_BYTES, "image/webp")
        assert replaced.status_code == 200, replaced.text
        second_url = replaced.json()["avatar_url"]
        assert second_url.endswith(".webp")
        assert second_url != first_url
        assert client.get(first_url).status_code == 404
        assert client.get(second_url).status_code == 200

        # Удаление фото.
        assert client.delete("/api/v1/auth/me/avatar", headers=alice).status_code == 204
        assert client.get("/api/v1/auth/me", headers=alice).json()["avatar_url"] is None
        assert client.get(second_url).status_code == 404
        assert client.delete("/api/v1/auth/me/avatar", headers=alice).status_code == 204

        # JPEG тоже поддерживается.
        jpeg = _upload_avatar(client, bob, JPEG_BYTES, "image/jpeg")
        assert jpeg.status_code == 200, jpeg.text
        assert jpeg.json()["avatar_url"].endswith(".jpg")


def test_profile_name_update_and_search_by_name(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        alice_id, alice_token = _register_and_login(
            client,
            identity_type="email",
            identifier="alice@university.ru",
            display_name="  Анна Волкова  ",
        )
        bob_id, bob_token = _register_and_login(
            client,
            identity_type="username",
            identifier="bob_student",
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)

        assert client.get("/api/v1/auth/me", headers=alice).json()["display_name"] == (
            "Анна Волкова"
        )
        assert client.get("/api/v1/auth/me", headers=bob).json()["display_name"] is None

        assert client.patch("/api/v1/auth/me", json={"display_name": "Имя"}).status_code == 401
        blank = client.patch("/api/v1/auth/me", json={"display_name": "   "}, headers=bob)
        assert blank.status_code == 422
        assert blank.json()["detail"] == "Имя должно содержать от 1 до 80 символов"
        long_name = client.patch("/api/v1/auth/me", json={"display_name": "x" * 81}, headers=bob)
        assert long_name.status_code == 422

        updated = client.patch(
            "/api/v1/auth/me",
            json={"display_name": "  Борис Смирнов  "},
            headers=bob,
        )
        assert updated.status_code == 200, updated.text
        assert updated.json() == {"display_name": "Борис Смирнов", "avatar_url": None}

        me = client.get("/api/v1/auth/me", headers=bob)
        assert me.json()["display_name"] == "Борис Смирнов"

        # Имя из профиля попадает в публичную карточку, ленту и поиск.
        profile = client.get(f"/api/v1/auth/users/{bob_id}", headers=alice)
        assert profile.json()["display_name"] == "Борис Смирнов"

        post = client.post("/api/v1/feed/posts", json={"text": "Привет от Бориса"}, headers=bob)
        assert post.status_code == 201
        assert post.json()["author"]["display_name"] == "Борис Смирнов"
        comment = client.post(
            f"/api/v1/feed/posts/{post.json()['id']}/comments",
            json={"text": "Комментарий"},
            headers=bob,
        )
        assert comment.json()["author"]["display_name"] == "Борис Смирнов"

        search = client.get("/api/v1/auth/users/search", params={"q": "борис"}, headers=alice)
        assert search.status_code == 200, search.text
        assert search.json()["items"] == [
            {
                "user_id": bob_id,
                "display_name": "Борис Смирнов",
                "identity_type": "username",
                "avatar_url": None,
            }
        ]

        search_by_email = client.get(
            "/api/v1/auth/users/search", params={"q": "ALICE@university"}, headers=bob
        )
        assert search_by_email.status_code == 200
        assert [item["user_id"] for item in search_by_email.json()["items"]] == [alice_id]
        assert search_by_email.json()["items"][0]["display_name"] == "Анна Волкова"

        self_search = client.get("/api/v1/auth/users/search", params={"q": "борис"}, headers=bob)
        assert self_search.json()["items"] == []

        # Регистрация с пустым именем отклоняется.
        bad_register = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "email",
                "identifier": "empty.name@university.ru",
                "password": PASSWORD,
                "display_name": "   ",
            },
        )
        assert bad_register.status_code == 422

        unknown_profile = client.get(f"/api/v1/auth/users/{uuid4()}", headers=alice)
        assert unknown_profile.status_code == 404

from pathlib import Path

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app

DEMO_LOGIN = "angelinchik@university.ru"
DEMO_PASSWORD = "vk20demo"

EXPECTED_FEED_NAMES = [
    "Ксюшенька",
    "Никита",
    "moneymontana",
    "Лиза",
    "bl",
    "Кристи",
    "Ярослав",
    "Полина",
    "viikkz",
    "gurrkl",
    "Jt's Merleeww",
    "FiIL",
    "Vero",
    "Vagovskiy",
    "silhouette",
    "Тимошк",
    "Яна Цыбанова",
    "Максим",
    "Санчез",
    "Иван Горбачев",
    "Ангелинчик",
    "812n",
    "Александр",
    ".",
    "Крист",
]


def _create_demo_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-demo-seed-test.db").as_posix()
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{db_path}",
        cors_origins=["http://localhost:3000"],
        session_ttl_days=7,
        media_dir=tmp_path / "media",
        seed_demo=True,
    )
    return TestClient(create_app(settings=settings))


def test_demo_seed_fills_feed_friends_chats_and_avatars(tmp_path: Path) -> None:
    with _create_demo_client(tmp_path) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": DEMO_LOGIN, "password": DEMO_PASSWORD},
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert login.json()["user"]["display_name"] == "Ангелинчик"

        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["display_name"] == "Ангелинчик"
        avatar_url = me.json()["avatar_url"]
        assert avatar_url and avatar_url.startswith("/media/avatars/demo_angelinchik")
        avatar = client.get(avatar_url)
        assert avatar.status_code == 200
        assert "svg" in avatar.headers["content-type"]

        feed = client.get("/api/v1/feed", headers=headers)
        assert feed.status_code == 200, feed.text
        items = feed.json()["items"]
        assert len(items) == len(EXPECTED_FEED_NAMES)
        # В ленте есть записи от каждого пользователя из списка, в нужном порядке.
        assert [item["author"]["display_name"] for item in items] == EXPECTED_FEED_NAMES
        assert all(item["author"]["avatar_url"] for item in items)

        first = items[0]
        assert first["author"]["display_name"] == "Ксюшенька"
        assert first["author"]["avatar_url"].startswith("/media/avatars/demo_ksyushenka")
        assert first["likes_count"] >= 4
        assert first["comments_count"] == 3
        assert any(item["liked_by_me"] for item in items)
        assert all(item["likes_count"] > 0 for item in items)
        assert all(item["comments_count"] > 0 for item in items)

        comments = client.get(f"/api/v1/feed/posts/{first['id']}/comments", headers=headers)
        assert comments.status_code == 200
        comment_items = comments.json()["items"]
        assert len(comment_items) == 3
        assert [item["author"]["display_name"] for item in comment_items] == [
            "Никита",
            "Лиза",
            "moneymontana",
        ]
        assert comment_items[0]["author"]["avatar_url"]

        angelina_post = next(
            item for item in items if item["author"]["display_name"] == "Ангелинчик"
        )
        assert "ламинирование" in angelina_post["text"]
        assert "ресниц" in angelina_post["text"]
        assert angelina_post["likes_count"] == 24
        assert angelina_post["liked_by_me"] is False
        assert all(item["likes_count"] <= 24 for item in items)
        assert angelina_post["likes_count"] == max(item["likes_count"] for item in items)

        friends = client.get("/api/v1/friends", headers=headers)
        assert friends.status_code == 200
        friend_items = friends.json()["items"]
        assert len(friend_items) >= 3
        assert friend_items[0]["user"]["avatar_url"]
        assert "Ксюшенька" in {item["user"]["display_name"] for item in friend_items}

        chats = client.get("/api/v1/chats", headers=headers)
        assert chats.status_code == 200, chats.text
        chat_items = chats.json()["items"]
        assert len(chat_items) >= 2
        assert all(chat["last_message"] is not None for chat in chat_items)
        assert all(chat["last_message"]["sender"]["avatar_url"] for chat in chat_items)
        assert "Ксюшенька" in {chat["title"] for chat in chat_items if chat["kind"] == "direct"}

        group_chat = next(chat for chat in chat_items if chat["title"] == "Проект по базам данных")
        messages = client.get(f"/api/v1/chats/{group_chat['id']}/messages", headers=headers)
        assert messages.status_code == 200
        assert len(messages.json()["items"]) == 5
        assert messages.json()["items"][0]["sender"]["display_name"] == "Ксюшенька"

        # Поиск работает и по имени, и по email.
        by_name = client.get("/api/v1/auth/users/search", params={"q": "максим"}, headers=headers)
        assert by_name.status_code == 200
        assert by_name.json()["items"][0]["display_name"] == "Максим"
        assert by_name.json()["items"][0]["avatar_url"]
        by_nickname = client.get(
            "/api/v1/auth/users/search", params={"q": "ангел"}, headers=headers
        )
        # Себя в поиске не показываем.
        assert by_nickname.status_code == 200
        assert by_nickname.json()["items"] == []

        # У основного демо-пользователя Ксюшеньки остаются входящая и исходящая заявки.
        ksyusha_login = client.post(
            "/api/v1/auth/login",
            json={"identifier": "ksyushenka@university.ru", "password": DEMO_PASSWORD},
        )
        assert ksyusha_login.status_code == 200, ksyusha_login.text
        ksyusha_headers = {"Authorization": f"Bearer {ksyusha_login.json()['access_token']}"}
        incoming = client.get("/api/v1/friends/requests/incoming", headers=ksyusha_headers)
        assert [item["user"]["display_name"] for item in incoming.json()["items"]] == ["viikkz"]
        outgoing = client.get("/api/v1/friends/requests/outgoing", headers=ksyusha_headers)
        assert [item["user"]["display_name"] for item in outgoing.json()["items"]] == [
            "Яна Цыбанова"
        ]
        ksyusha_chats = client.get("/api/v1/chats", headers=ksyusha_headers)
        assert ksyusha_chats.status_code == 200
        assert len(ksyusha_chats.json()["items"]) >= 5

        # Повторный запуск не дублирует демо-данные: после перезапуска те же 25 записей.
    with _create_demo_client(tmp_path) as client_again:
        login = client_again.post(
            "/api/v1/auth/login",
            json={"identifier": DEMO_LOGIN, "password": DEMO_PASSWORD},
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        feed = client_again.get("/api/v1/feed", headers=headers)
        assert len(feed.json()["items"]) == 25

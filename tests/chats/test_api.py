from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app

PASSWORD = "correct-horse-battery"


def _create_test_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-chats-test.db").as_posix()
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


def test_direct_chat_messages_and_access_control(tmp_path: Path) -> None:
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

        # --- Без авторизации чаты недоступны ---
        assert client.get("/api/v1/chats").status_code == 401
        assert client.post("/api/v1/chats/direct", json={"user_id": bob_id}).status_code == 401
        assert (
            client.post(
                "/api/v1/chats/groups",
                json={"title": "Группа", "member_ids": [bob_id]},
            ).status_code
            == 401
        )
        assert client.get(f"/api/v1/chats/{uuid4()}").status_code == 401
        assert client.get(f"/api/v1/chats/{uuid4()}/messages").status_code == 401
        assert (
            client.post(f"/api/v1/chats/{uuid4()}/messages", json={"text": "Привет"}).status_code
            == 401
        )

        # --- Открытие личного чата ---
        self_chat = client.post("/api/v1/chats/direct", json={"user_id": alice_id}, headers=alice)
        assert self_chat.status_code == 422
        assert self_chat.json()["detail"] == "Нельзя начать переписку с самим собой"

        unknown_chat = client.post(
            "/api/v1/chats/direct", json={"user_id": str(uuid4())}, headers=alice
        )
        assert unknown_chat.status_code == 404
        assert unknown_chat.json()["detail"] == "Пользователь не найден"

        opened = client.post("/api/v1/chats/direct", json={"user_id": bob_id}, headers=alice)
        assert opened.status_code == 200, opened.text
        opened_body = opened.json()
        chat_id = opened_body["id"]
        assert opened_body["kind"] == "direct"
        assert opened_body["title"] == "bob_student"
        assert opened_body["owner_id"] is None
        assert {member["user_id"] for member in opened_body["members"]} == {
            alice_id,
            bob_id,
        }
        members_by_id = {member["user_id"]: member for member in opened_body["members"]}
        assert members_by_id[bob_id]["display_name"] == "bob_student"
        assert members_by_id[bob_id]["identity_type"] == "username"
        assert members_by_id[alice_id]["display_name"] == "alice@university.ru"

        reopened_by_bob = client.post(
            "/api/v1/chats/direct", json={"user_id": alice_id}, headers=bob
        )
        assert reopened_by_bob.status_code == 200
        assert reopened_by_bob.json()["id"] == chat_id
        assert reopened_by_bob.json()["title"] == "alice@university.ru"

        # Повторное открытие не создаёт дубликат.
        alice_chats = client.get("/api/v1/chats", headers=alice)
        assert alice_chats.status_code == 200
        alice_items = alice_chats.json()["items"]
        assert len(alice_items) == 1
        assert alice_items[0]["id"] == chat_id
        assert alice_items[0]["kind"] == "direct"
        assert alice_items[0]["title"] == "bob_student"
        assert alice_items[0]["last_message"] is None

        # --- Валидация сообщений ---
        empty_message = client.post(
            f"/api/v1/chats/{chat_id}/messages", json={"text": "   "}, headers=alice
        )
        assert empty_message.status_code == 422
        assert "от 1 до 2000" in empty_message.json()["detail"]

        long_message = client.post(
            f"/api/v1/chats/{chat_id}/messages",
            json={"text": "x" * 2001},
            headers=alice,
        )
        assert long_message.status_code == 422

        # --- Переписка ---
        first = client.post(
            f"/api/v1/chats/{chat_id}/messages",
            json={"text": "  Привет, Боб!  "},
            headers=alice,
        )
        assert first.status_code == 201, first.text
        first_body = first.json()
        assert first_body["chat_id"] == chat_id
        assert first_body["text"] == "Привет, Боб!"
        assert first_body["sender"] == {
            "id": alice_id,
            "display_name": "alice@university.ru",
            "identity_type": "email",
            "avatar_url": None,
        }

        second = client.post(
            f"/api/v1/chats/{chat_id}/messages",
            json={"text": "Привет, Алиса!"},
            headers=bob,
        )
        assert second.status_code == 201
        second_body = second.json()
        assert second_body["sender"]["id"] == bob_id

        history = client.get(f"/api/v1/chats/{chat_id}/messages", headers=alice)
        assert history.status_code == 200
        history_items = history.json()["items"]
        assert [item["id"] for item in history_items] == [
            first_body["id"],
            second_body["id"],
        ]
        assert [item["text"] for item in history_items] == [
            "Привет, Боб!",
            "Привет, Алиса!",
        ]
        assert [item["sender"]["id"] for item in history_items] == [alice_id, bob_id]

        limited = client.get(
            f"/api/v1/chats/{chat_id}/messages",
            params={"limit": 1},
            headers=alice,
        )
        assert limited.status_code == 200
        assert [item["id"] for item in limited.json()["items"]] == [second_body["id"]]

        assert (
            client.get(
                f"/api/v1/chats/{chat_id}/messages",
                params={"limit": 0},
                headers=alice,
            ).status_code
            == 422
        )
        assert (
            client.get(
                f"/api/v1/chats/{chat_id}/messages",
                params={"limit": 101},
                headers=alice,
            ).status_code
            == 422
        )

        # --- Список чатов показывает последнее сообщение ---
        bob_chats = client.get("/api/v1/chats", headers=bob)
        assert bob_chats.status_code == 200
        bob_items = bob_chats.json()["items"]
        assert len(bob_items) == 1
        assert bob_items[0]["id"] == chat_id
        assert bob_items[0]["title"] == "alice@university.ru"
        assert bob_items[0]["last_message"]["text"] == "Привет, Алиса!"
        assert bob_items[0]["last_message"]["sender"]["id"] == bob_id
        assert bob_items[0]["last_message"]["sender"]["display_name"] == "bob_student"

        detail = client.get(f"/api/v1/chats/{chat_id}", headers=bob)
        assert detail.status_code == 200
        assert detail.json()["kind"] == "direct"
        assert detail.json()["title"] == "alice@university.ru"
        assert len(detail.json()["members"]) == 2

        # --- Чужой пользователь не имеет доступа к личному чату ---
        stranger_list = client.get("/api/v1/chats", headers=charlie)
        assert stranger_list.status_code == 200
        assert stranger_list.json()["items"] == []

        stranger_detail = client.get(f"/api/v1/chats/{chat_id}", headers=charlie)
        assert stranger_detail.status_code == 403
        assert stranger_detail.json()["detail"] == "Вы не состоите в этом чате"

        stranger_history = client.get(f"/api/v1/chats/{chat_id}/messages", headers=charlie)
        assert stranger_history.status_code == 403

        stranger_send = client.post(
            f"/api/v1/chats/{chat_id}/messages",
            json={"text": "Можно я тоже?"},
            headers=charlie,
        )
        assert stranger_send.status_code == 403

        # --- Несуществующий чат ---
        assert client.get(f"/api/v1/chats/{uuid4()}", headers=alice).status_code == 404
        assert client.get(f"/api/v1/chats/{uuid4()}/messages", headers=alice).status_code == 404
        assert (
            client.post(
                f"/api/v1/chats/{uuid4()}/messages",
                json={"text": "Привет"},
                headers=alice,
            ).status_code
            == 404
        )


def test_group_chat_creation_and_messaging(tmp_path: Path) -> None:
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
        _, dave_token = _register_and_login(
            client, identity_type="phone", identifier="+79991234567"
        )
        alice = _auth_header(alice_token)
        bob = _auth_header(bob_token)
        charlie = _auth_header(charlie_token)
        dave = _auth_header(dave_token)

        # --- Валидация группового чата ---
        blank_title = client.post(
            "/api/v1/chats/groups",
            json={"title": "   ", "member_ids": [bob_id, charlie_id]},
            headers=alice,
        )
        assert blank_title.status_code == 422
        assert "Название чата" in blank_title.json()["detail"]

        long_title = client.post(
            "/api/v1/chats/groups",
            json={"title": "x" * 101, "member_ids": [bob_id, charlie_id]},
            headers=alice,
        )
        assert long_title.status_code == 422

        too_small = client.post(
            "/api/v1/chats/groups",
            json={"title": "Только вдвоём", "member_ids": [bob_id]},
            headers=alice,
        )
        assert too_small.status_code == 422
        assert "минимум двух других участников" in too_small.json()["detail"]

        unknown_member = client.post(
            "/api/v1/chats/groups",
            json={
                "title": "С неизвестным",
                "member_ids": [bob_id, str(uuid4())],
            },
            headers=alice,
        )
        assert unknown_member.status_code == 404
        assert unknown_member.json()["detail"] == "Один или несколько участников не найдены"

        # --- Создание группы (себя и дубликаты в списке можно передавать) ---
        created = client.post(
            "/api/v1/chats/groups",
            json={
                "title": "  Проект по БД  ",
                "member_ids": [alice_id, bob_id, charlie_id, bob_id],
            },
            headers=alice,
        )
        assert created.status_code == 201, created.text
        created_body = created.json()
        group_id = created_body["id"]
        assert created_body["kind"] == "group"
        assert created_body["title"] == "Проект по БД"
        assert created_body["owner_id"] == alice_id
        member_ids = {member["user_id"] for member in created_body["members"]}
        assert member_ids == {alice_id, bob_id, charlie_id}
        assert len(created_body["members"]) == 3
        names_by_id = {
            member["user_id"]: member["display_name"] for member in created_body["members"]
        }
        assert names_by_id[bob_id] == "bob_student"
        assert names_by_id[charlie_id] == "charlie@university.ru"

        # --- Все участники видят группу в списке, посторонний — нет ---
        for token, expected_title in (
            (alice, "Проект по БД"),
            (bob, "Проект по БД"),
            (charlie, "Проект по БД"),
        ):
            chats = client.get("/api/v1/chats", headers=token)
            assert chats.status_code == 200
            items = chats.json()["items"]
            assert len(items) == 1
            assert items[0]["id"] == group_id
            assert items[0]["kind"] == "group"
            assert items[0]["title"] == expected_title
            assert items[0]["last_message"] is None

        dave_chats = client.get("/api/v1/chats", headers=dave)
        assert dave_chats.status_code == 200
        assert dave_chats.json()["items"] == []

        detail = client.get(f"/api/v1/chats/{group_id}", headers=charlie)
        assert detail.status_code == 200
        assert detail.json()["title"] == "Проект по БД"
        assert detail.json()["owner_id"] == alice_id
        assert len(detail.json()["members"]) == 3

        assert client.get(f"/api/v1/chats/{group_id}", headers=dave).status_code == 403
        assert client.get(f"/api/v1/chats/{group_id}/messages", headers=dave).status_code == 403
        assert (
            client.post(
                f"/api/v1/chats/{group_id}/messages",
                json={"text": "Я не участник"},
                headers=dave,
            ).status_code
            == 403
        )

        # --- Сообщения в группе ---
        first = client.post(
            f"/api/v1/chats/{group_id}/messages",
            json={"text": "Привет команде!"},
            headers=alice,
        )
        assert first.status_code == 201
        second = client.post(
            f"/api/v1/chats/{group_id}/messages",
            json={"text": "На связи"},
            headers=bob,
        )
        assert second.status_code == 201

        history = client.get(f"/api/v1/chats/{group_id}/messages", headers=charlie)
        assert history.status_code == 200
        items = history.json()["items"]
        assert [item["text"] for item in items] == ["Привет команде!", "На связи"]
        assert [item["sender"]["id"] for item in items] == [alice_id, bob_id]
        assert items[1]["sender"]["display_name"] == "bob_student"

        # После сообщений чат остаётся в списке с последним сообщением.
        for token, sender_id in (
            (alice, bob_id),
            (bob, bob_id),
            (charlie, bob_id),
        ):
            chats = client.get("/api/v1/chats", headers=token)
            assert chats.status_code == 200
            chat_items = chats.json()["items"]
            assert len(chat_items) == 1
            assert chat_items[0]["id"] == group_id
            assert chat_items[0]["last_message"]["text"] == "На связи"
            assert chat_items[0]["last_message"]["sender"]["id"] == sender_id

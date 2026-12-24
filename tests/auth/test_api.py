from pathlib import Path

from fastapi.testclient import TestClient

from core.config import Settings
from main import create_app


def _create_test_client(tmp_path: Path) -> TestClient:
    db_path = (tmp_path / "vk20-test.db").as_posix()
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{db_path}",
        cors_origins=["http://localhost:3000"],
        session_ttl_days=7,
        media_dir=tmp_path / "media",
        seed_demo=False,
    )
    # Схема SQLite создаётся автоматически в lifespan приложения.
    return TestClient(create_app(settings=settings))


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_auth_flow_with_bearer_session(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        register = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "email",
                "identifier": " Student@University.RU ",
                "password": "correct-horse-battery",
            },
        )
        assert register.status_code == 201
        registered = register.json()
        assert registered["status"] == "active"
        assert registered["identity_type"] == "email"
        assert registered["identifier"] == "student@university.ru"
        user_id = registered["user_id"]

        duplicate = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "email",
                "identifier": "student@university.ru",
                "password": "another-password",
            },
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["detail"] == "Этот идентификатор уже зарегистрирован"

        unauthorized = client.get("/api/v1/auth/me")
        assert unauthorized.status_code == 401
        assert unauthorized.json()["detail"] == "Требуется авторизация"

        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": "STUDENT@university.ru", "password": "correct-horse-battery"},
        )
        assert login.status_code == 200
        login_body = login.json()
        assert login_body["user"]["id"] == user_id
        assert login_body["token_type"] == "bearer"
        access_token = login_body["access_token"]
        assert isinstance(access_token, str) and len(access_token) > 20
        assert "set-cookie" not in login.headers

        wrong_scheme = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Basic {access_token}"},
        )
        assert wrong_scheme.status_code == 401

        me = client.get("/api/v1/auth/me", headers=_auth_header(access_token))
        assert me.status_code == 200
        me_body = me.json()
        assert me_body["user_id"] == user_id
        assert me_body["status"] == "active"
        assert me_body["identities"] == [
            {"identity_type": "email", "identifier": "student@university.ru"}
        ]

        logout = client.post("/api/v1/auth/logout", headers=_auth_header(access_token))
        assert logout.status_code == 204

        after_logout = client.get("/api/v1/auth/me", headers=_auth_header(access_token))
        assert after_logout.status_code == 401
        assert after_logout.json()["detail"] == "Сессия не найдена. Войдите снова"


def test_phone_and_username_registration_and_errors(tmp_path: Path) -> None:
    with _create_test_client(tmp_path) as client:
        weak_password = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "email",
                "identifier": "student@university.ru",
                "password": "short",
            },
        )
        assert weak_password.status_code == 422
        assert "от 8 до 128" in weak_password.json()["detail"]

        invalid_identifier = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "email",
                "identifier": "not-an-email",
                "password": "correct-horse-battery",
            },
        )
        assert invalid_identifier.status_code == 422

        invalid_type = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "telegram",
                "identifier": "student",
                "password": "correct-horse-battery",
            },
        )
        assert invalid_type.status_code == 422

        phone = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "phone",
                "identifier": "8 (999) 123-45-67",
                "password": "correct-horse-battery",
            },
        )
        assert phone.status_code == 201
        assert phone.json()["identifier"] == "+79991234567"

        phone_login = client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "+7 999 123-45-67",
                "password": "correct-horse-battery",
            },
        )
        assert phone_login.status_code == 200
        assert phone_login.json()["user"]["id"] == phone.json()["user_id"]
        phone_token = phone_login.json()["access_token"]

        username = client.post(
            "/api/v1/auth/register",
            json={
                "identity_type": "username",
                "identifier": "Student_2026",
                "password": "correct-horse-battery",
            },
        )
        assert username.status_code == 201
        assert username.json()["identifier"] == "student_2026"

        username_login = client.post(
            "/api/v1/auth/login",
            json={"identifier": "STUDENT_2026", "password": "correct-horse-battery"},
        )
        assert username_login.status_code == 200
        assert username_login.json()["user"]["id"] == username.json()["user_id"]

        wrong_password = client.post(
            "/api/v1/auth/login",
            json={"identifier": "student_2026", "password": "wrong-password"},
        )
        assert wrong_password.status_code == 401
        assert wrong_password.json()["detail"] == "Неверный идентификатор или пароль"

        unknown_identifier = client.post(
            "/api/v1/auth/login",
            json={"identifier": "nobody@university.ru", "password": "correct-horse-battery"},
        )
        assert unknown_identifier.status_code == 401
        assert unknown_identifier.json()["detail"] == "Неверный идентификатор или пароль"

        assert (
            client.post("/api/v1/auth/logout", headers=_auth_header(phone_token)).status_code == 204
        )
        assert (
            client.post("/api/v1/auth/logout", headers=_auth_header(phone_token)).status_code == 401
        )

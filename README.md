# VK 2.0

Учебный проект студенческой социальной сети — ранняя стадия в духе ВКонтакте.
Сейчас реализованы модули **auth** (регистрация, вход по email / телефону / логину,
серверные сессии с Bearer-токеном, свой профиль с фото и именем, публичные карточки
пользователей и выход), **friends** (поиск пользователей по имени и контактам, заявки в
друзья, принятие/отклонение/отмена, список друзей, удаление из друзей и статус связи),
**feed** (публикация коротких записей, общая лента и лента «только друзья», лайки и
комментарии) и **chats** (личные переписки и групповые чаты с историей сообщений).
В интерфейсе на шапке есть гирлянда, которую можно включать и выключать, имена и
аватарки ведут в публичные профили, а первый запуск наполнен живыми демо-пользователями,
записями, друзьями и чатами и украшен плавными анимациями.

- **Backend:** Python 3.13, FastAPI, SQLAlchemy Core (без ORM), Dishka, PostgreSQL 17, Alembic.
- **Frontend:** Nuxt 4 (SPA, `ssr: false`), Vue 3, TypeScript.
- **Архитектура:** модульный монолит, DDD-слои внутри каждого модуля, общение модулей через Facade.
- **Запуск:** `start.bat` без Docker (локальный демо-режим на SQLite) или PostgreSQL в Docker / Docker Compose.

## Быстрый старт

### Вариант 1: локальный просмотр без Docker (SQLite-демо)

Для запуска на другом компьютере достаточно Windows и подключения к интернету при
первом старте: скрипт сам скачает `uv`, Python 3.13 (через `uv`), Node.js 22 и все
зависимости. Заранее устанавливать `uv`, Python или Node.js не нужно. Docker и
PostgreSQL для этого режима не нужны.

Дважды кликните `start.bat` или выполните в корне проекта:

```powershell
.\start.bat
```

Что делает скрипт `scripts/start.ps1`:

1. Находит `uv` (в PATH, `VK20_UV`, `%USERPROFILE%\.local\bin` или `.tools\uv`),
   а если его нет — скачивает `uv` в `.tools/uv/`.
2. Проверяет `.venv` (если папка скопирована с другого компьютера и не работает —
   пересоздаёт её) и выполняет `uv sync --frozen`; при необходимости `uv` сам
   скачивает Python 3.13.
3. Готовит локальную SQLite-базу `.data/vk20.db`; таблицы создаются автоматически
   при старте backend (только для SQLite-демо-режима).
4. Запускает backend (`uvicorn`) на `http://localhost:8000`.
5. Находит подходящий Node.js 22.22+ (в PATH, `VK20_NODE_DIR`, `Program Files` или
   `.tools/`), при отсутствии скачивает Node 22 LTS в `.tools/`; при первом запуске
   на компьютере (или после изменения `package-lock.json` / версии Node) ставит
   зависимости frontend через `npm install`, запускает Nuxt dev-сервер и открывает
   браузер.
6. По нажатию Enter останавливает backend и frontend (данные остаются в `.data/vk20.db`).

Скачанные инструменты лежат в `.tools/` (папка в `.gitignore`). Чтобы проверить запуск
«с нуля», достаточно перенести проект без `.venv`, `frontend/node_modules`, `.tools`,
`.run` и `.data` — `start.bat` восстановит всё сам.

После запуска:

| Сервис | Адрес |
| --- | --- |
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000/api/v1 |
| Swagger UI | http://localhost:8000/docs |
| Health-check | http://localhost:8000/health |

Полезные флаги:

- `.\start.bat -Postgres` — PostgreSQL 17 в Docker и миграции Alembic, backend и frontend
  при этом запускаются на хосте (нужен Docker Desktop);
- `.\start.bat -Docker` — весь стек (PostgreSQL + backend + frontend) через Docker Compose;
- `.\start.bat -NoBrowser` — не открывать браузер.

Логи запуска пишутся в `.run/backend.log`, `.run/frontend.log`. Если прошлый запуск
VK 2.0 остался в фоне и занимает порты `8000` или `3000`, скрипт сам остановит его
процессы и запустит серверы заново; чужие программы на этих портах не затрагиваются —
скрипт сообщит, какой процесс мешает запуску.

### Демо-данные и быстрый вход

`start.bat` (и Docker Compose) включает `VK20_SEED_DEMO=true`: при первом старте backend
сам создаёт 25 пользователей с фото профиля и по одной записи от каждого в ленте (всего
25 записей с лайками и комментариями), дружбу, входящую и исходящую заявки, личные и
групповые чаты с сообщениями. Имена в ленте: Ксюшенька, Никита, moneymontana, Лиза, bl,
Кристи, Ярослав, Полина, viikkz, gurrkl, Jt's Merleeww, FiIL, Vero, Vagovskiy,
silhouette, Тимошк, Яна Цыбанова, Максим, Санчез, Иван Горбачев, Ангелинчик, 812n,
Александр, ., Крист. Повторный запуск ничего не дублирует — проверяется наличие
демо-пользователя Ксюшеньки. Фото профилей хранятся в `.data/media/avatars` (в Docker —
в томе `media_data`) и раздаются backend по `/media/...`.

На странице входа есть кнопка «Войти как Ангелинчик». Вручную демо-аккаунт:
`angelinchik@university.ru` / `vk20demo` (у остальных демо-студентов тот же пароль:
`ksyushenka@university.ru`, `nikita@university.ru`, `moneymontana@university.ru`,
`liza@university.ru` и т. д.). У Ангелинчика уже есть запись о ламинировании ресниц
с 24 лайками, друг Ксюшенька, личный чат с ней и группа «Проект по базам данных». Чтобы
отключить автонаполнение, задайте `VK20_SEED_DEMO=false` и удалите `.data/vk20.db`.

### Вариант 2: PostgreSQL в Docker и локальный backend (`-Postgres`)

```powershell
.\start.bat -Postgres
```

Скрипт поднимает PostgreSQL 17 в Docker (`docker compose up -d postgres`), ждёт
готовности, применяет миграции `python -m alembic upgrade head`, затем запускает
backend и frontend на хосте. По Enter backend, frontend и запущенный скриптом
контейнер PostgreSQL останавливаются (данные сохраняются в томе `vk20_postgres_data`).

### Вариант 3: всё в Docker Compose (`-Docker`)

```bash
docker compose up --build
```

Или `.\start.bat -Docker`. После старта фронтенд доступен на http://localhost:3000,
backend — на http://localhost:8000. Backend-контейнер при старте сам выполняет
`python -m alembic upgrade head`, затем запускает `uvicorn`. Остановить:
`docker compose down`, удалить и данные БД: `docker compose down -v`.

### Переменные окружения

Скопируйте `.env.example` в `.env` при необходимости изменить пароли, порт PostgreSQL,
порт API или CORS. Скрипт `scripts/start.ps1` читает `POSTGRES_DB`, `POSTGRES_USER`,
`POSTGRES_PASSWORD` и `POSTGRES_PORT` из `.env` (или использует значения по умолчанию).

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | `vk20` | Доступы к PostgreSQL (Docker Compose) |
| `POSTGRES_PORT` | `5432` | Порт PostgreSQL на хосте (для backend, запущенного на хосте) |
| `VK20_PUBLIC_API_BASE` | `http://localhost:8000/api/v1` | Адрес API для браузера (frontend) |
| `VK20_CORS_ORIGINS` | `["http://localhost:3000"]` | Разрешённые origin'ы (JSON-массив) |
| `VK20_SESSION_TTL_DAYS` | `30` | Срок жизни сессии (bearer-токена) в днях |
| `VK20_DATABASE_URL` | `postgresql+psycopg://vk20:vk20@localhost:5432/vk20` | DSN PostgreSQL для backend и Alembic; SQLite-демо скрипт выставляет сам |
| `VK20_MEDIA_DIR` | `.data/media` | Каталог загруженных фото профилей; раздаётся по `/media/...` (в Docker — `/app/media`) |
| `VK20_SEED_DEMO` | `false` (`true` в `start.bat` и Docker Compose) | Наполнять базу демо-пользователями, лентой, друзьями и чатами при старте |

## Миграции Alembic

Для PostgreSQL схема БД (`auth.*`, `friends.friendships`, `feed.posts`, `feed.post_likes`,
`feed.post_comments`, `chats.*`) создаётся и обновляется **только миграциями Alembic**.
Автосоздания таблиц при старте приложения для PostgreSQL нет. В локальном SQLite-демо-режиме (`start.bat` без флагов)
таблицы создаются автоматически при старте — это временный режим, чтобы посмотреть
проект без Docker. `Alembic` берёт URL из настроек backend (`VK20_DATABASE_URL` / `.env`),
а `target_metadata` — из `core.database.metadata`.

```text
alembic.ini                       # конфиг Alembic (script_location, логирование)
alembic/
├── env.py                        # подключение к БД, target_metadata, offline/online режимы
├── script.py.mako                # шаблон для новых ревизий
└── versions/
    ├── 0001_initial_auth_schema.py      # CREATE SCHEMA auth + 4 таблицы и индексы
    ├── 0002_friendships_and_posts.py    # схемы friends и feed: friendships, posts
    ├── 0003_chats_and_messages.py       # схема chats: чаты, участники, сообщения
    ├── 0004_feed_likes_and_comments.py  # схема feed: post_likes, post_comments
    └── 0005_user_profile_fields.py      # auth.users: display_name и avatar_url
```

Основные команды (из корня проекта, PostgreSQL должен быть запущен):

```bash
# Поднять PostgreSQL для локальной разработки
docker compose up -d postgres

# Применить все миграции
uv run alembic upgrade head

# Создать новую миграцию после изменения таблиц (autogenerate)
uv run alembic revision --autogenerate -m "add profile tables"

# Откатить последнюю миграцию
uv run alembic downgrade -1

# Посмотреть SQL без подключения к БД
uv run alembic upgrade head --sql
```

При добавлении таблиц нового модуля импортируйте их в `alembic/env.py` (по аналогии с
`modules.auth.infrastructure.tables`), чтобы autogenerate видел их в `metadata`.
В Docker-образ backend (`Dockerfile`) копируются `alembic.ini` и `alembic/`, а команда
запуска контейнера — `python -m alembic upgrade head && exec uvicorn ...`.

## Локальная разработка без скрипта

Для PostgreSQL нужны Docker, Python 3.13 и Node.js 22.22+ (для Nuxt 4.7).

```powershell
# 1. PostgreSQL в Docker
docker compose up -d postgres

# 2. Backend (из корня VK_2.0)
$env:VK20_DATABASE_URL = "postgresql+psycopg://vk20:vk20@localhost:5432/vk20"
uv sync
uv run alembic upgrade head
uv run uvicorn main:app --app-dir src --reload --port 8000

# 3. Frontend (второй терминал)
cd frontend
npm install
$env:NUXT_PUBLIC_API_BASE = "http://localhost:8000/api/v1"
npm run dev
```

Без Docker можно запустить на SQLite-демо: укажите
`$env:VK20_DATABASE_URL = "sqlite+aiosqlite:///./.data/vk20.db"` и пропустите шаги
с Docker и Alembic — таблицы создадутся автоматически при старте backend. Чтобы при
ручном запуске тоже появились демо-студенты, лента и чаты, добавьте
`$env:VK20_SEED_DEMO = "true"` (каталог фото при необходимости задаётся через
`$env:VK20_MEDIA_DIR`).

### Проверки

```bash
# Backend (из корня VK_2.0)
uv run python -m pytest          # 52 теста: домен, интеракторы, identity provider, DatabaseProvider, миграции, API auth и фото профиля, social (друзья, лента, лайки, комментарии, профили), demo-seed и chats
uv run python -m ruff check src tests
uv run python -m ruff format --check src tests

# Frontend
cd frontend
npm run typecheck
npm run build
```

Интеграционные API-тесты не требуют Docker и PostgreSQL: они собирают реальный
Dishka-контейнер с настоящими репозиториями SQLAlchemy Core поверх SQLite
(с трансляцией схем `auth`, `friends`, `feed` и `chats` → основная схема SQLite). Корректность
миграций отдельно проверяется генерацией offline-SQL для PostgreSQL. В PostgreSQL схема
обновляется только Alembic, а в SQLite-демо-режиме таблицы создаются при старте backend.

## Структура проекта

```text
VK_2.0/
├── pyproject.toml            # uv init, зависимости backend (включая alembic)
├── uv.lock
├── Dockerfile                # backend: multi-stage uv → python:3.13-slim + миграции при старте
├── docker-compose.yml        # postgres + backend + frontend
├── alembic.ini               # конфигурация Alembic
├── alembic/                  # env.py, script.py.mako, versions/
├── start.bat                 # локальный просмотр без Docker (SQLite), см. флаги
├── scripts/start.ps1         # SQLite-демо / -Postgres / -Docker + uvicorn + Nuxt
├── .env.example
├── src/                      # backend (src-layout, [tool.uv] package = false)
│   ├── main.py               # composition root: FastAPI, Dishka, роутеры, /media, lifespan
│   ├── seed_demo.py          # демо-наполнение: 25 пользователей, лента, друзья, чаты (идемпотентно)
│   ├── demo_assets/avatars/  # 25 иллюстрированных фото демо-пользователей (SVG)
│   ├── core/
│   │   ├── config.py         # Settings (pydantic-settings), env-префикс VK20_
│   │   ├── identity_provider.py  # IdentityProvider, SessionTokenGetter (ABC для всех модулей)
│   │   ├── di.py             # AppProvider (engine), build_container()
│   │   └── database/
│   │       ├── __init__.py   # metadata для таблиц и Alembic + init_sqlite_database() для демо
│   │       ├── provider.py   # DatabaseProvider: соединение + TransactionManager
│   │       └── transaction_manager/
│   │           ├── base.py       # TransactionManager (ABC)
│   │           └── sqlalchemy.py # SQLAlchemyTransactionManager
│   ├── modules/
│   │   ├── auth/
│   │   │   ├── domain/
│   │   │   │   ├── entities.py       # User, Identity, Credential, Session
│   │   │   │   ├── value_objects.py  # IdentityType, нормализация идентификаторов
│   │   │   │   └── exceptions.py
│   │   │   ├── application/
│   │   │   │   ├── errors.py
│   │   │   │   └── interactors/      # все интеракторы + их DTO в одном файле
│   │   │   │       ├── register.py
│   │   │   │       ├── login.py
│   │   │   │       ├── logout.py
│   │   │   │       ├── authenticate_session.py
│   │   │   │       ├── get_current_user.py
│   │   │   │       ├── get_user_by_id.py
│   │   │   │       ├── get_user_profile.py    # публичная карточка пользователя
│   │   │   │       ├── search_users.py        # поиск по имени и идентификаторам
│   │   │   │       ├── upload_avatar.py       # валидация JPG/PNG/WebP до 5 МБ
│   │   │   │       ├── delete_avatar.py
│   │   │   │       ├── update_profile.py      # смена отображаемого имени
│   │   │   │       └── get_user_summaries.py
│   │   │   ├── infrastructure/
│   │   │   │   ├── tables.py         # SQLAlchemy Core Table: users, identity, credential, sessions
│   │   │   │   ├── repositories.py   # интерфейсы + SQLAlchemy-реализации
│   │   │   │   ├── avatar_storage.py # AvatarStorage + LocalAvatarStorage (файлы в media_dir/avatars)
│   │   │   │   ├── security.py       # интерфейсы + Argon2 hasher, токены, hash_session_token
│   │   │   │   ├── identity_provider.py  # HTTPIdentityProvider
│   │   │   │   └── provider.py       # Dishka: репозитории, сервисы, IdentityProvider, интеракторы
│   │   │   └── presentation/
│   │   │       ├── facade.py         # публичный Facade auth (в т.ч. поиск и сводки пользователей)
│   │   │       ├── provider.py       # Dishka: AuthFacade, SessionTokenGetter
│   │   │       └── http/
│   │   │           ├── routes.py      # тонкие FastAPI-ручки
│   │   │           ├── schemas.py     # Pydantic-схемы HTTP-контракта
│   │   │           ├── token_getter.py # HTTPBearerTokenGetter
│   │   │           └── errors.py      # AuthError → HTTP-статусы
│   │   ├── friends/
│   │   │   ├── domain/
│   │   │   │   ├── entities.py        # Friendship (каноническая пара, заявки, доступы)
│   │   │   │   ├── value_objects.py   # FriendshipStatus
│   │   │   │   └── exceptions.py
│   │   │   ├── application/interactors/  # send_request, list_friends, list_requests,
│   │   │   │                             # accept/decline/cancel_request, remove_friend,
│   │   │   │                             # get_friend_ids, get_friendship_status
│   │   │   ├── infrastructure/
│   │   │   │   ├── tables.py          # friends.friendships
│   │   │   │   ├── repositories.py    # FriendshipRepository + SQLAlchemy-реализация
│   │   │   │   └── provider.py
│   │   │   └── presentation/
│   │   │       ├── facade.py          # FriendsFacade.get_friend_ids для других модулей
│   │   │       ├── provider.py
│   │   │       └── http/              # routes, schemas, errors
│   │   ├── feed/
│   │   │   ├── domain/
│   │   │   │   ├── entities.py        # Post, PostLike, PostComment (валидация и доступы)
│   │   │   │   └── exceptions.py
│   │   │   ├── application/interactors/  # create_post, list_feed, delete_post,
│   │   │   │                             # like_post, unlike_post, list_comments,
│   │   │   │                             # create_comment, delete_comment
│   │   │   ├── infrastructure/
│   │   │   │   ├── tables.py          # feed.posts, feed.post_likes, feed.post_comments
│   │   │   │   ├── repositories.py    # Post / PostLike / PostComment репозитории
│   │   │   │   └── provider.py
│   │   │   └── presentation/
│   │   │       ├── facade.py          # FeedFacade.list_posts
│   │   │       ├── provider.py
│   │   │       └── http/              # routes, schemas, errors
│   │   └── chats/
│   │       ├── domain/
│   │       │   ├── entities.py        # Chat, ChatMember, Message (валидация и доступы)
│   │       │   ├── value_objects.py   # ChatKind (direct / group)
│   │       │   └── exceptions.py
│   │       ├── application/interactors/  # open_direct_chat, create_group_chat, list_chats,
│   │       │                             # get_chat, list_messages, send_message
│   │       ├── infrastructure/
│   │       │   ├── tables.py          # chats.chats, chats.chat_members, chats.messages
│   │       │   ├── repositories.py    # Chat / ChatMember / Message репозитории
│   │       │   └── provider.py
│   │       └── presentation/
│   │           ├── facade.py          # ChatsFacade.get_chat
│   │           ├── provider.py
│   │           └── http/              # routes, schemas, errors
│   └── utils/
├── tests/
│   ├── auth/                 # тесты домена, интеракторов, identity provider, token getter, API auth и фото/имени профиля
│   ├── social/               # доменные тесты дружбы/записей/лайков/комментариев и API-тесты поиска, друзей, ленты, реакций и публичных профилей
│   ├── chats/                # доменные тесты чатов и API-тесты переписок и групп
│   ├── test_database_provider.py
│   ├── test_demo_seed.py     # проверка демо-наполнения, аватаров и идемпотентности seed
│   └── test_migrations.py
└── frontend/                 # Nuxt 4, лежит в корне рядом с backend
    ├── Dockerfile
    ├── nuxt.config.ts
    ├── package.json / package-lock.json
    └── app/
        ├── app.vue
        ├── assets/css/main.css
        ├── components/AppHeader.vue (меню, фото, гирлянда и её переключатель), UserAvatar.vue (фото или инициалы)
        ├── composables/useApi.ts, useAuth.ts, useMediaUrl.ts
        ├── layouts/default.vue
        ├── middleware/auth.ts, guest.ts
        ├── pages/index.vue, login.vue (демо-вход), register.vue (имя), profile.vue (фото и имя),
        │   friends.vue, feed.vue, messages.vue, users/[id].vue
        ├── plugins/auth.ts
        ├── types/auth.ts, social.ts, chat.ts
        └── utils/apiError.ts, sessionToken.ts, social.ts
```

## Архитектура backend

### Слои модуля

| Слой | Что содержит | Правила |
| --- | --- | --- |
| `domain` | Сущности, value-объекты/enum'ы, доменные исключения | Чистые классы без Pydantic, dataclass, SQLAlchemy и FastAPI. Приватные атрибуты, доступ только через `@property`. Создание нового объекта — только `Class.create(...)`. |
| `application` | Интеракторы и DTO в `interactors/` | Каждый интерактор лежит в своём файле вместе со своими входными/выходными DTO-датаклассами. Интерактор принимает DTO, оркестрирует домен, репозитории и `TransactionManager`. |
| `infrastructure` | Таблицы Core, репозитории, безопасность, Identity Provider, Dishka | Реализации и их интерфейсы лежат **в одном слое и одном файле**. Загрузка из БД — вручную, с заполнением приватных атрибутов сущности; `create()` при этом не вызывается. |
| `presentation` | FastAPI-ручки, Pydantic-схемы, Facade, HTTP-адаптеры | Ручки не содержат бизнес-логики: только DTO → интерактор → ответ. Публичный интерфейс модуля — `presentation/facade.py`. |

### Где лежат интерфейсы

- `infrastructure/repositories.py` — `UserRepository`, `IdentityRepository`,
  `CredentialRepository`, `SessionRepository` и их SQLAlchemy-реализации;
- `infrastructure/avatar_storage.py` — `AvatarStorage` и `LocalAvatarStorage` для файлов
  фото профиля в `VK20_MEDIA_DIR/avatars`;
- `infrastructure/security.py` — `PasswordHasher`, `SessionTokenService` и реализации
  `Argon2PasswordHasher`, `SecretsSessionTokenService`;
- `core/identity_provider.py` — **общие для всех модулей** `IdentityProvider` и
  `SessionTokenGetter` (исключение из правила «рядом с реализацией», так как контракт
  используется другими модулями);
- `core/database/transaction_manager/` — `TransactionManager` и `SQLAlchemyTransactionManager`;
- `core/database/provider.py` — `DatabaseProvider`: соединение и `TransactionManager` для запроса.

Интеракторы импортируют интерфейсы репозиториев/сервисов только для типизации
(`TYPE_CHECKING`), а конкретные реализации подставляет Dishka. `core.identity_provider`
и `core.database.transaction_manager` — общие контракты ядра, поэтому доступны приложению.

### Домен и загрузка из БД

Пример: `User.create()` генерирует `UUID`, ставит статус и время создания. Когда
`SqlAlchemyUserRepository` читает строку из `auth.users`, он создаёт объект через
`object.__new__(User)` и напрямую заполняет `_id`, `_status`, `_created_at`. Это
сделано намеренно: `create()` отвечает только за рождение новой сущности и не
используется как конструктор из persistence-данных.

### Транзакции: TransactionManager

В каждом интеракторе есть `transaction_manager: TransactionManager` (из
`core.database.transaction_manager`). `UnitOfWork` больше нет.

```python
class TransactionManager(ABC):
    @abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError
```

`SQLAlchemyTransactionManager` оборачивает `AsyncConnection`: `commit()` коммитит
транзакцию, при `IntegrityError` откатывает, пишет предупреждение в лог и пробрасывает
ошибку; `rollback()` откатывает изменения.

- Изменяющие интеракторы (`register`, `login`, `logout`) вызывают
  `await self._transaction_manager.commit()` напрямую после успешных операций — без
  `try/except` и контекстных менеджеров внутри интерактора.
- Read-only интеракторы (`get_current_user`, `get_user_by_id`, `authenticate_session`)
  тоже получают `TransactionManager` в конструкторе, но не открывают запись.
- `DatabaseProvider` (`core/database/provider.py`) на каждый запрос открывает
  соединение и отдаёт его в Dishka. Если сценарий завершился исключением,
  провайдер откатывает незакоммиченную транзакцию и пробрасывает ошибку дальше
  (в том числе при `IntegrityError`). Там же создаётся `TransactionManager` поверх
  этого соединения.

### Модульный монолит и Facade

В проекте четыре бизнес-модуля: `auth`, `friends`, `feed` и `chats`. Они общаются друг с
другом только через публичные Facade и общие контракты ядра:

```python
from core.identity_provider import IdentityProvider
from modules.auth.presentation.facade import AuthFacade
from modules.friends.presentation.facade import FriendsFacade
```

- `friends` использует `AuthFacade.get_user_summaries` для имён пользователей в DTO и
  проверки существования адресата заявки.
- `feed` использует `AuthFacade.get_user_summaries` для авторов записей и комментариев и
  `FriendsFacade.get_friend_ids` для фильтра «только друзья». Напрямую репозитории
  `auth` или `friends` не импортируются.
- `friends` отдаёт `FriendsFacade.get_friend_ids` другим модулям, а статус связи для
  публичного профиля вычисляет собственный интерактор `get_friendship_status`.
- `chats` использует `AuthFacade.get_user_summaries` для имён участников, авторов
  сообщений и проверки существования пользователей при создании чата.

- `IdentityProvider` прокидывается Dishka в интеракторы других модулей. Методы:
  `get_current_user_id()` и `get_current_session_id()`. Реализация `HTTPIdentityProvider`
  читает Bearer-токен из запроса, проверяет сессию и пользователя и кеширует результат
  на время запроса.
- `AuthFacade.authenticate(token)` и `AuthFacade.get_user(user_id)` — публичные
  операции для межмодульных сценариев. Они вызывают интеракторы `auth`, не раскрывая
  его репозитории и доменные сущности.
- Чтобы подключить новый модуль, добавьте его `*InfrastructureProvider`,
  `*PresentationProvider` в `create_container()` в `src/main.py`, подключите роутер и
  импортируйте таблицы модуля в `alembic/env.py`. Ядро (`core`) при этом не импортирует
  модули.

### Identity Provider и сессии (Bearer)

Интерфейсы в `core/identity_provider.py`:

```python
class SessionTokenGetter(ABC):
    @abstractmethod
    async def get(self) -> str | None:
        raise NotImplementedError()

class IdentityProvider(ABC):
    @abstractmethod
    async def get_current_user_id(self) -> UUID:
        raise NotImplementedError()

    @abstractmethod
    async def get_current_session_id(self) -> UUID:
        raise NotImplementedError()
```

Реализации в модуле auth:

- `HTTPBearerTokenGetter` (`presentation/http/token_getter.py`) — читает заголовок
  `Authorization: Bearer <token>`, проверяет схему и максимальную длину токена.
- `HTTPIdentityProvider` (`infrastructure/identity_provider.py`) — получает токен через
  `SessionTokenGetter`, ищет сессию по SHA-256 хешу, проверяет срок действия, загружает
  пользователя и проверяет, что он активен; кеширует активную сессию на время запроса.
  При ошибке бросает `UnauthorizedError` (или `SessionExpiredError` — его наследник).

Поток аутентификации:

1. `POST /api/v1/auth/register` принимает `identity_type` (`email` / `phone` / `username`),
   идентификатор и пароль. Идентификатор нормализуется в домене (email и логин — в
   нижний регистр, телефон — в формат `+79991234567`). Пароль проверяется на длину
   8–128 символов и хешируется Argon2id.
2. `POST /api/v1/auth/login` сам определяет тип идентификатора по вводу, проверяет
   пароль и создаёт запись в `auth.sessions`. В БД хранится только SHA-256 хеш токена,
   а клиенту в JSON возвращается `access_token` (сырой токен), `token_type: "bearer"`,
   `expires_at` и данные пользователя. Cookie не используется.
3. Клиент передаёт `Authorization: Bearer <access_token>`. `GET /api/v1/auth/me`
   через `IdentityProvider` находит неистёкшую сессию и возвращает профиль с
   привязанными идентификаторами.
4. `POST /api/v1/auth/logout` удаляет текущую сессию из БД.
5. Профиль: `PATCH /api/v1/auth/me` меняет отображаемое имя (`display_name`, 1–80
   символов). `POST /api/v1/auth/me/avatar` принимает **сырые байты** изображения
   (JPG, PNG или WebP, до 5 МБ; формат определяется по сигнатуре файла, а не по
   заголовку) и сохраняет файл в `VK20_MEDIA_DIR/avatars`, возвращая URL вида
   `/media/avatars/<uuid>.<ext>`. `DELETE /api/v1/auth/me/avatar` удаляет фото. При
   замене старый файл удаляется. Фото раздаются FastAPI как статика `/media`, а URL
   хранится в `auth.users.avatar_url`; `display_name` и `avatar_url` попадают в сводки
   пользователей (`AuthFacade.get_user_summaries`) и ответы модулей `friends`, `feed`,
   `chats`. Поиск пользователей ищет и по `display_name` (без учёта регистра, включая
   кириллицу), и по email/телефону/логину. Если имя не задано, используется основной
   идентификатор пользователя.

Ошибки домена/приложения централизованно переводятся в HTTP-коды в
`presentation/http/errors.py`: 401 — неверные данные/нет валидной сессии, 403 — блокировка
при входе, 409 — занятый идентификатор, 422 — ошибки валидации (включая пустое/длинное
имя и неподходящий формат или размер фото).

### Таблицы модулей

| Таблица | Назначение | Ключевые поля |
| --- | --- | --- |
| `users` | Пользователь | `id`, `status`, `display_name`, `avatar_url`, `created_at` |
| `identity` | Идентификаторы входа | `id`, `user_id`, `type`, `identifier`, `created_at`; уникальность `(type, identifier)` |
| `credential` | Доступы пользователя | `id`, `user_id`, `type`, `secret` (хеш пароля), `created_at`; уникальность `(user_id, type)` |
| `sessions` | Серверные сессии | `id`, `user_id`, `token_hash`, `expires_at`, `created_at`; уникальность `token_hash` |

Все внешние ключи ссылаются на `auth.users.id` с `ON DELETE CASCADE`.
Определения таблиц — в `src/modules/*/infrastructure/tables.py`, DDL — в
`alembic/versions/0001_initial_auth_schema.py`, `0002_friendships_and_posts.py`,
`0003_chats_and_messages.py`, `0004_feed_likes_and_comments.py` и
`0005_user_profile_fields.py`.

**Друзья (схема `friends`)**

- `friendships`: `id`, `user_low_id`, `user_high_id`, `requester_id`, `status`
  (`pending` / `accepted`), `created_at`, `updated_at`.
- Пара хранится канонически (`user_low_id < user_high_id`), на неё наложено уникальное
  ограничение `uq_friends_friendships_pair` — повторная заявка в любую сторону
  возвращает `409`.
- `requester_id` — инициатор заявки и должен совпадать с одним из участников пары
  (проверяется CHECK-ограничениями). Доменная сущность `Friendship` проверяет, что
  принимать/отклонять заявку может только адресат, отменять — только инициатор,
  удалять из друзей — только участник принятой дружбы.

**Лента (схема `feed`)**

- `posts`: `id`, `author_id`, `text`, `created_at`; CHECK на длину текста
  1–1000 символов; `author_id` → `auth.users.id` `ON DELETE CASCADE`.
- `post_likes`: `post_id`, `user_id`, `created_at`; первичный ключ `(post_id, user_id)`
  не даёт поставить один лайк дважды, оба внешних ключа — `ON DELETE CASCADE`,
  индекс по `user_id`.
- `post_comments`: `id`, `post_id`, `author_id`, `text`, `created_at`; CHECK на длину
  текста 1–1000 символов, индексы по `(post_id, created_at)` и `author_id`, оба
  внешних ключа — `ON DELETE CASCADE`.
- Текст обрезается по краям в `Post.create`; пустой или слишком длинный текст даёт
  `422`. Лента отдаёт записи от новых к старым; опция `friends_only=true` оставляет
  записи текущего пользователя и его принятых друзей. Удалить запись может только автор.
- Лайк идемпотентен (`POST`/`DELETE .../like`), повторный вызов не создаёт дубль и
  возвращает актуальные `likes_count` и `liked_by_me`. Комментарии отдаются в
  хронологическом порядке; удалить комментарий может только его автор (`403` для
  чужого). В ответе ленты у каждой записи есть `likes_count`, `comments_count` и
  `liked_by_me` текущего пользователя. При удалении записи её лайки и комментарии
  удаляются.

**Чаты (схема `chats`)**

- `chats`: `id`, `kind` (`direct` / `group`), `title`, `owner_id`,
  `direct_user_low_id`, `direct_user_high_id`, `created_at`, `updated_at`. CHECK
  `ck_chats_chats_shape` требует, чтобы у личного чата не было названия и владельца, а
  пара пользователей хранилась канонически (`low < high`); у группы есть название,
  владелец и нет пары. Уникальность `uq_chats_chats_direct_pair` не даёт создать два
  личных чата между одними и теми же пользователями.
- `chat_members`: `chat_id`, `user_id`, `joined_at`; первичный ключ `(chat_id, user_id)`,
  оба внешних ключа — `ON DELETE CASCADE` в `chats.chats` и `auth.users`.
- `messages`: `id`, `chat_id`, `sender_id`, `text`, `created_at`; CHECK на длину текста
  1–2000 символов, индексы по `(chat_id, created_at)` и `sender_id`.
- `POST /api/v1/chats/direct` идемпотентно возвращает существующий личный чат или создаёт
  новый; с самим собой — `422`, с неизвестным пользователем — `404`. Групповой чат
  требует название 1–100 символов и минимум двух других участников; дубликаты и сам
  создатель в `member_ids` игнорируются. Доступ к деталям, сообщениям и отправке есть
  только у участников чата (`403` для постороннего, `404` для несуществующего чата).
  Отправка сообщения обновляет `updated_at` чата, поэтому список чатов отсортирован по
  последней активности и содержит последнее сообщение.

## HTTP API

| Метод | Путь | Авторизация | Ответ |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | нет | `201`: `user_id`, `status`, `identity_type`, `identifier`; тело может содержать необязательное `display_name` (1–80 символов) |
| `POST` | `/api/v1/auth/login` | нет | `200`: `access_token`, `token_type: "bearer"`, `user` (включая `display_name`, `avatar_url`), `expires_at` |
| `POST` | `/api/v1/auth/logout` | `Authorization: Bearer <token>` | `204`, сессия удалена |
| `GET` | `/api/v1/auth/me` | `Authorization: Bearer <token>` | `200`: `user_id`, `status`, `created_at`, `display_name`, `avatar_url`, `identities` |
| `PATCH` | `/api/v1/auth/me` | `Authorization: Bearer <token>` | `200`: `display_name`, `avatar_url`; тело `{"display_name": "Ксюшенька"}` |
| `POST` | `/api/v1/auth/me/avatar` | `Authorization: Bearer <token>` | `200`: `{"avatar_url": "/media/avatars/..."}`; тело — сырые байты JPG/PNG/WebP до 5 МБ, `Content-Type: image/...` |
| `DELETE` | `/api/v1/auth/me/avatar` | `Authorization: Bearer <token>` | `204`, фото удалено |
| `GET` | `/api/v1/auth/users/search?q=&limit=` | да | `200`: `items` — пользователи (`user_id`, `display_name`, `identity_type`, `avatar_url`), кроме себя; поиск по имени и контактам; `limit` 1..50 |
| `GET` | `/api/v1/auth/users/{user_id}` | да | `200`: публичная карточка (`user_id`, `display_name`, `identity_type`, `status`, `created_at`, `avatar_url`); `404`, если пользователя нет |
| `POST` | `/api/v1/friends/requests` | да | `201`: заявка (`id`, `user`, `status`, `created_at`); тело `{"user_id": "..."}` |
| `GET` | `/api/v1/friends/requests/incoming` | да | `200`: входящие заявки |
| `GET` | `/api/v1/friends/requests/outgoing` | да | `200`: исходящие заявки |
| `POST` | `/api/v1/friends/requests/{id}/accept` | да (адресат) | `200`: `friendship_id`, `user`, `since` |
| `POST` | `/api/v1/friends/requests/{id}/decline` | да (адресат) | `204` |
| `DELETE` | `/api/v1/friends/requests/{id}` | да (инициатор) | `204` — отмена исходящей заявки |
| `GET` | `/api/v1/friends` | да | `200`: список принятых друзей |
| `GET` | `/api/v1/friends/status/{user_id}` | да | `200`: связь с пользователем (`user_id`, `status`: `none` / `outgoing_pending` / `incoming_pending` / `friends` / `self`, `friendship_id`, `since`); `404`, если пользователя нет |
| `DELETE` | `/api/v1/friends/{friend_id}` | да (участник дружбы) | `204` |
| `GET` | `/api/v1/feed?limit=&friends_only=` | да | `200`: `items` — записи от новых к старым (`id`, `author` с `avatar_url`, `text`, `created_at`, `likes_count`, `comments_count`, `liked_by_me`) |
| `POST` | `/api/v1/feed/posts` | да | `201`: созданная запись (`likes_count: 0`, `comments_count: 0`, `liked_by_me: false`); тело `{"text": "..."}` |
| `DELETE` | `/api/v1/feed/posts/{post_id}` | да (автор) | `204`; лайки и комментарии записи удаляются |
| `POST` | `/api/v1/feed/posts/{post_id}/like` | да | `200`: `post_id`, `likes_count`, `liked_by_me: true`; повторный вызов идемпотентен |
| `DELETE` | `/api/v1/feed/posts/{post_id}/like` | да | `200`: `post_id`, `likes_count`, `liked_by_me: false`; повторный вызов идемпотентен |
| `GET` | `/api/v1/feed/posts/{post_id}/comments` | да | `200`: `items` — комментарии в хронологическом порядке (`id`, `post_id`, `author`, `text`, `created_at`) |
| `POST` | `/api/v1/feed/posts/{post_id}/comments` | да | `201`: комментарий (`id`, `post_id`, `author`, `text`, `created_at`); тело `{"text": "..."}` (1–1000 символов) |
| `DELETE` | `/api/v1/feed/posts/{post_id}/comments/{comment_id}` | да (автор комментария) | `204` |
| `GET` | `/api/v1/chats` | да | `200`: `items` — чаты пользователя (`id`, `kind`, `title`, `avatar_url` собеседника для личных, `updated_at`, `last_message`), новые сверху |
| `POST` | `/api/v1/chats/direct` | да | `200`: личный чат (`id`, `kind`, `title`, `owner_id`, `created_at`, `updated_at`, `members`); тело `{"user_id": "..."}` |
| `POST` | `/api/v1/chats/groups` | да | `201`: групповой чат; тело `{"title": "...", "member_ids": ["..."]}` (минимум 2 других участника) |
| `GET` | `/api/v1/chats/{chat_id}` | да (участник) | `200`: детали чата и участники |
| `GET` | `/api/v1/chats/{chat_id}/messages?limit=` | да (участник) | `200`: `items` — последние сообщения в хронологическом порядке; `limit` 1..100 (по умолчанию 50) |
| `POST` | `/api/v1/chats/{chat_id}/messages` | да (участник) | `201`: сообщение (`id`, `chat_id`, `sender`, `text`, `created_at`); тело `{"text": "..."}` |
| `GET` | `/health` | нет | `200`: `{"status": "ok"}` |

Примеры:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"identity_type":"email","identifier":"student@university.ru","password":"correct-horse-battery"}'

# В ответе придет access_token — сохраните его в переменную TOKEN
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"student@university.ru","password":"correct-horse-battery"}'

TOKEN="<access_token из ответа login>"
curl http://localhost:8000/api/v1/auth/me -H "Authorization: Bearer $TOKEN"

# Имя и фото профиля (тело запроса — сами байты изображения)
curl -X PATCH http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"display_name":"Ксюшенька"}'
curl -X POST http://localhost:8000/api/v1/auth/me/avatar \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: image/png" \
  --data-binary @avatar.png
curl -X DELETE http://localhost:8000/api/v1/auth/me/avatar -H "Authorization: Bearer $TOKEN"
curl -X POST http://localhost:8000/api/v1/auth/logout -H "Authorization: Bearer $TOKEN"

# Поиск пользователя, публичный профиль, заявка в друзья и лента
curl "http://localhost:8000/api/v1/auth/users/search?q=student" -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/v1/auth/users/<UUID пользователя>" -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/v1/friends/status/<UUID пользователя>" -H "Authorization: Bearer $TOKEN"
curl -X POST http://localhost:8000/api/v1/friends/requests \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"user_id":"<UUID другого пользователя>"}'
curl -X POST http://localhost:8000/api/v1/feed/posts \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"Первая запись в ленте"}'
curl "http://localhost:8000/api/v1/feed?friends_only=true" -H "Authorization: Bearer $TOKEN"

# Лайки и комментарии к записи
curl -X POST "http://localhost:8000/api/v1/feed/posts/<post_id>/like" -H "Authorization: Bearer $TOKEN"
curl -X DELETE "http://localhost:8000/api/v1/feed/posts/<post_id>/like" -H "Authorization: Bearer $TOKEN"
curl -X POST "http://localhost:8000/api/v1/feed/posts/<post_id>/comments" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"Отличная запись!"}'
curl "http://localhost:8000/api/v1/feed/posts/<post_id>/comments" -H "Authorization: Bearer $TOKEN"

# Личный чат, группа и сообщения
curl -X POST http://localhost:8000/api/v1/chats/direct \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"user_id":"<UUID собеседника>"}'
curl -X POST http://localhost:8000/api/v1/chats/groups \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Проект по БД","member_ids":["<UUID 1>","<UUID 2>"]}'
curl -X POST http://localhost:8000/api/v1/chats/<chat_id>/messages \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"Привет!"}'
curl http://localhost:8000/api/v1/chats -H "Authorization: Bearer $TOKEN"
```

Коды ошибок API: `401` — нет валидной сессии, `403` — действие с чужой заявкой/записью,
удаление чужого комментария или чат без участия пользователя, `404` — пользователь,
заявка, запись, комментарий или чат не найдены (в том числе неизвестный участник
группы), `409` — дубликат заявки, уже друзья, недопустимое состояние заявки или
существующий личный чат, `422` — ошибки валидации (включая пустой текст
записи/комментария/сообщения, пустое или длинное имя, пустой/слишком большой файл или
неподходящий формат фото, чат с самим собой, название группы и минимум участников).
В теле ошибки — `{"detail": "..."}`.

## Frontend

Nuxt-приложение работает в SPA-режиме и общается с API по `NUXT_PUBLIC_API_BASE`.
После логина `access_token` сохраняется в `localStorage` (утилита
`app/utils/sessionToken.ts`), а `useApi` автоматически добавляет заголовок
`Authorization: Bearer <token>` к каждому запросу. CORS на backend разрешает origin
`http://localhost:3000`.

Страницы:

- `/` — лендинг с рассказом о возможностях; для вошедшего пользователя — кнопки
  «Открыть ленту», «Сообщения» и «Мой профиль»;
- `/login` — вход по почте, телефону или логину, а также кнопка демо-входа «Войти как
  Ангелинчик»;
- `/register` — регистрация с именем (необязательно), паролем и выбором способа входа:
  почта, телефон или логин;
- `/profile` — защищённая страница профиля (middleware `auth`): фото профиля с
  загрузкой/заменой/удалением (клиентская проверка JPG/PNG/WebP до 5 МБ), изменение
  имени, контакты, дата регистрации и выход;
- `/users/{id}` — защищённый публичный профиль пользователя (middleware `auth`): фото,
  имя и дата регистрации; кнопки «Добавить в друзья» / «Отменить заявку» / «Принять
  заявку» / «Отклонить» / «Удалить из друзей» в зависимости от текущего статуса связи и
  кнопка «Написать», открывающая личный чат. Свой `id` перенаправляет в `/profile`,
  неизвестный пользователь показывает экран «Пользователь не найден»;
- `/friends` — защищённая страница друзей: поиск по имени, email, телефону или логину,
  отправка заявки, входящие (принять/отклонить) и исходящие (отменить) заявки, список
  друзей с удалением и кнопкой «Написать»; фото и имена ведут в публичные профили;
- `/feed` — защищённая лента: форма публикации записи (до 1000 символов), переключатель
  «Все записи» / «Только друзья», удаление своих записей, лайк/снятие лайка с
  обновлением счётчика по ответу API, раскрывающийся блок комментариев с загрузкой,
  отправкой и удалением своих комментариев; фото, имена авторов записей и комментариев
  кликабельны и ведут в профиль;
- `/messages` — защищённые сообщения: список чатов с фото собеседника и последним
  сообщением, переписка с отправкой по Enter (до 2000 символов), создание личного чата
  через поиск пользователя и группового чата с названием и выбором минимум двух
  участников; новые сообщения подгружаются опросом раз в 5 секунд, активный чат можно
  открыть по ссылке `/messages?chat=<id>`; имя и фото отправителя и заголовок личного
  чата ведут в публичный профиль собеседника.

В интерфейсе не показывается техническая информация (UUID, способ входа, хеши паролей,
названия модулей): пользователи видят человеческие имена, фото и понятные действия.
В шапке сайта для вошедшего пользователя доступны ссылки «Лента», «Друзья», «Сообщения»
и «Мой профиль» (плюс кликабельные фото и имя), поэтому в свой профиль можно попасть с
любой страницы. Там же находится кнопка-лампочка «Гирлянда на шапке»: она включает и
выключает анимированную CSS-гирлянду из лампочек на верхней кромке шапки (с учётом
`prefers-reduced-motion`), а выбор сохраняется в `localStorage` под ключом
`vk20:garland-enabled` (по умолчанию гирлянда включена). После успешной регистрации
клиент автоматически выполняет вход и переходит в профиль. Гостевые страницы (`/login`,
`/register`) используют middleware `guest` и перенаправляют уже вошедшего пользователя
в `/profile`.

Анимации сделаны на CSS-переходах и `@keyframes` без сторонних библиотек: плавная смена
страниц (`NuxtPage` transition в `app.vue`), появление шапок, панелей, карточек записей
и списков с небольшой задержкой, «подпрыгивание» сердечка при лайке, раскрытие и
появление комментариев, появление сообщений в чате, масштабирование модальных окон,
подъём карточек и кнопок при наведении, плавное переключение фона обложки профиля и
«парящее» превью на главной. При `prefers-reduced-motion: reduce` все анимации и
переходы отключаются.

## Что дальше

- Расширенный профиль студента (вуз, группа, обложка профиля, галерея фото) + миграция Alembic.
- Сообщества, события, загрузка медиа, ответы на комментарии и уведомления о лайках.
- Уведомления о новых заявках в друзья и записях друзей.
- Подтверждение телефона/email, восстановление пароля, rate limiting входа
  (под это в исходном ТЗ были `login_attempts` и `one_time_codes`).
- Выбор хранения bearer-токена для продакшена (сейчас `localStorage` как простой
  SPA-вариант; альтернатива — HttpOnly cookie).

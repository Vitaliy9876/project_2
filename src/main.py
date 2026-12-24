import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dishka import AsyncContainer
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings, get_settings
from core.database import init_sqlite_database
from core.di import build_container

# Явный импорт таблиц гарантирует, что metadata знает о таблицах всех модулей
# к моменту создания SQLite-схемы в демо-режиме.
from modules.auth.infrastructure import tables as _auth_tables  # noqa: F401
from modules.auth.infrastructure.provider import AuthInfrastructureProvider
from modules.auth.presentation.http.errors import register_auth_error_handlers
from modules.auth.presentation.http.routes import router as auth_router
from modules.auth.presentation.provider import AuthPresentationProvider
from modules.chats.infrastructure import tables as _chats_tables  # noqa: F401
from modules.chats.infrastructure.provider import ChatsInfrastructureProvider
from modules.chats.presentation.http.errors import register_chats_error_handlers
from modules.chats.presentation.http.routes import router as chats_router
from modules.chats.presentation.provider import ChatsPresentationProvider
from modules.feed.infrastructure import tables as _feed_tables  # noqa: F401
from modules.feed.infrastructure.provider import FeedInfrastructureProvider
from modules.feed.presentation.http.errors import register_feed_error_handlers
from modules.feed.presentation.http.routes import router as feed_router
from modules.feed.presentation.provider import FeedPresentationProvider
from modules.friends.infrastructure import tables as _friends_tables  # noqa: F401
from modules.friends.infrastructure.provider import FriendsInfrastructureProvider
from modules.friends.presentation.http.errors import register_friends_error_handlers
from modules.friends.presentation.http.routes import router as friends_router
from modules.friends.presentation.provider import FriendsPresentationProvider

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def create_container(settings: Settings) -> AsyncContainer:
    return build_container(
        settings,
        AuthInfrastructureProvider(),
        AuthPresentationProvider(),
        FriendsInfrastructureProvider(),
        FriendsPresentationProvider(),
        ChatsInfrastructureProvider(),
        ChatsPresentationProvider(),
        FeedInfrastructureProvider(),
        FeedPresentationProvider(),
    )


def create_app(
    *,
    settings: Settings | None = None,
    container: AsyncContainer | None = None,
) -> FastAPI:
    """Composition root приложения.

    Для PostgreSQL схема создаётся и обновляется миграциями Alembic
    (``alembic upgrade head``). Для локального SQLite-режима без Docker
    таблицы создаются автоматически при старте приложения.
    """
    resolved_settings = settings or get_settings()
    resolved_container = container or create_container(resolved_settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            media_dir = resolved_settings.media_dir
            media_dir.mkdir(parents=True, exist_ok=True)
            if resolved_settings.database_url.startswith("sqlite"):
                engine = await resolved_container.get(AsyncEngine)
                await init_sqlite_database(engine)
            if resolved_settings.seed_demo:
                from seed_demo import seed_demo_data

                engine = await resolved_container.get(AsyncEngine)
                await seed_demo_data(engine, media_dir)
            yield
        finally:
            await resolved_container.close()

    app = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        description="VK 2.0 — студенческая социальная сеть. Модульный монолит.",
        lifespan=lifespan,
    )

    # Сначала Dishka, затем CORS: CORS- middleware должен быть внешним,
    # чтобы добавлять заголовки и к ответам на ошибки.
    setup_dishka(resolved_container, app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(friends_router, prefix="/api/v1")
    app.include_router(feed_router, prefix="/api/v1")
    app.include_router(chats_router, prefix="/api/v1")
    app.mount(
        "/media",
        StaticFiles(directory=str(resolved_settings.media_dir), check_dir=False),
        name="media",
    )
    register_auth_error_handlers(app)
    register_friends_error_handlers(app)
    register_feed_error_handlers(app)
    register_chats_error_handlers(app)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()

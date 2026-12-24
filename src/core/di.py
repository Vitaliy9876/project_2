from collections.abc import AsyncIterator

from dishka import AsyncContainer, Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import FastapiProvider
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from core.config import Settings
from core.database.provider import DatabaseProvider


class AppProvider(Provider):
    @provide(scope=Scope.APP)
    async def provide_engine(self, settings: Settings) -> AsyncIterator[AsyncEngine]:
        # SQLite используется только в интеграционных тестах; рабочий режим — PostgreSQL.
        if settings.database_url.startswith("sqlite"):
            engine = create_async_engine(
                settings.database_url,
                pool_pre_ping=True,
                execution_options={
                    "schema_translate_map": {
                        "auth": None,
                        "friends": None,
                        "feed": None,
                        "chats": None,
                    }
                },
            )
        else:
            engine = create_async_engine(
                settings.database_url,
                pool_pre_ping=True,
            )
        try:
            yield engine
        finally:
            await engine.dispose()


def build_container(settings: Settings, *module_providers: Provider) -> AsyncContainer:
    """Собирает DI-контейнер: ядро + FastAPI-контекст + провайдеры модулей."""
    return make_async_container(
        AppProvider(),
        DatabaseProvider(),
        FastapiProvider(),
        *module_providers,
        context={Settings: settings},
    )

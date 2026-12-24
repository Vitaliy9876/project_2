from datetime import timedelta

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncConnection

from core.config import Settings
from core.database.transaction_manager import TransactionManager
from core.identity_provider import IdentityProvider, SessionTokenGetter
from modules.auth.application.interactors.authenticate_session import (
    AuthenticateSessionInteractor,
)
from modules.auth.application.interactors.delete_avatar import DeleteAvatarInteractor
from modules.auth.application.interactors.get_current_user import GetCurrentUserInteractor
from modules.auth.application.interactors.get_user_by_id import GetUserByIdInteractor
from modules.auth.application.interactors.get_user_profile import (
    GetUserProfileInteractor,
)
from modules.auth.application.interactors.get_user_summaries import (
    GetUserSummariesInteractor,
)
from modules.auth.application.interactors.login import LoginInteractor
from modules.auth.application.interactors.logout import LogoutInteractor
from modules.auth.application.interactors.register import RegisterInteractor
from modules.auth.application.interactors.search_users import SearchUsersInteractor
from modules.auth.application.interactors.update_profile import UpdateProfileInteractor
from modules.auth.application.interactors.upload_avatar import UploadAvatarInteractor
from modules.auth.infrastructure.avatar_storage import AvatarStorage, LocalAvatarStorage
from modules.auth.infrastructure.identity_provider import HTTPIdentityProvider
from modules.auth.infrastructure.repositories import (
    CredentialRepository,
    IdentityRepository,
    SessionRepository,
    SqlAlchemyCredentialRepository,
    SqlAlchemyIdentityRepository,
    SqlAlchemySessionRepository,
    SqlAlchemyUserRepository,
    UserRepository,
)
from modules.auth.infrastructure.security import (
    Argon2PasswordHasher,
    PasswordHasher,
    SecretsSessionTokenService,
    SessionTokenService,
)


class AuthInfrastructureProvider(Provider):
    # --- Репозитории и транзакции (на запрос, в рамках одного соединения) ---

    @provide(scope=Scope.REQUEST)
    def user_repository(self, connection: AsyncConnection) -> UserRepository:
        return SqlAlchemyUserRepository(connection)

    @provide(scope=Scope.REQUEST)
    def identity_repository(self, connection: AsyncConnection) -> IdentityRepository:
        return SqlAlchemyIdentityRepository(connection)

    @provide(scope=Scope.REQUEST)
    def credential_repository(self, connection: AsyncConnection) -> CredentialRepository:
        return SqlAlchemyCredentialRepository(connection)

    @provide(scope=Scope.REQUEST)
    def session_repository(self, connection: AsyncConnection) -> SessionRepository:
        return SqlAlchemySessionRepository(connection)

    # --- Инфраструктурные сервисы (на приложение) ---

    @provide(scope=Scope.APP)
    def password_hasher(self) -> PasswordHasher:
        return Argon2PasswordHasher()

    @provide(scope=Scope.APP)
    def session_token_service(self) -> SessionTokenService:
        return SecretsSessionTokenService()

    @provide(scope=Scope.APP)
    def avatar_storage(self, settings: Settings) -> AvatarStorage:
        return LocalAvatarStorage(settings.media_dir)

    # --- Identity Provider (интерфейс в core, реализация в auth) ---

    @provide(scope=Scope.REQUEST)
    def identity_provider(
        self,
        session_token_getter: SessionTokenGetter,
        sessions: SessionRepository,
        users: UserRepository,
    ) -> IdentityProvider:
        return HTTPIdentityProvider(
            session_token_getter=session_token_getter,
            session_repository=sessions,
            user_repository=users,
        )

    # --- Интеракторы (на запрос) ---

    @provide(scope=Scope.REQUEST)
    def register_interactor(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        credentials: CredentialRepository,
        hasher: PasswordHasher,
        transaction_manager: TransactionManager,
    ) -> RegisterInteractor:
        return RegisterInteractor(
            users=users,
            identities=identities,
            credentials=credentials,
            hasher=hasher,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def login_interactor(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        credentials: CredentialRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher,
        tokens: SessionTokenService,
        transaction_manager: TransactionManager,
        settings: Settings,
    ) -> LoginInteractor:
        return LoginInteractor(
            users=users,
            identities=identities,
            credentials=credentials,
            sessions=sessions,
            hasher=hasher,
            tokens=tokens,
            transaction_manager=transaction_manager,
            session_ttl=timedelta(days=settings.session_ttl_days),
        )

    @provide(scope=Scope.REQUEST)
    def authenticate_session_interactor(
        self,
        sessions: SessionRepository,
        users: UserRepository,
        tokens: SessionTokenService,
        transaction_manager: TransactionManager,
    ) -> AuthenticateSessionInteractor:
        return AuthenticateSessionInteractor(
            sessions=sessions,
            users=users,
            tokens=tokens,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def logout_interactor(
        self,
        identity_provider: IdentityProvider,
        sessions: SessionRepository,
        transaction_manager: TransactionManager,
    ) -> LogoutInteractor:
        return LogoutInteractor(
            identity_provider=identity_provider,
            sessions=sessions,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_current_user_interactor(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        identities: IdentityRepository,
        transaction_manager: TransactionManager,
    ) -> GetCurrentUserInteractor:
        return GetCurrentUserInteractor(
            identity_provider=identity_provider,
            users=users,
            identities=identities,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_user_by_id_interactor(
        self,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> GetUserByIdInteractor:
        return GetUserByIdInteractor(
            users=users,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_user_profile_interactor(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        identities: IdentityRepository,
        transaction_manager: TransactionManager,
    ) -> GetUserProfileInteractor:
        return GetUserProfileInteractor(
            identity_provider=identity_provider,
            users=users,
            identities=identities,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def search_users_interactor(
        self,
        identity_provider: IdentityProvider,
        identities: IdentityRepository,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> SearchUsersInteractor:
        return SearchUsersInteractor(
            identity_provider=identity_provider,
            identities=identities,
            users=users,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def upload_avatar_interactor(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        avatar_storage: AvatarStorage,
        transaction_manager: TransactionManager,
    ) -> UploadAvatarInteractor:
        return UploadAvatarInteractor(
            identity_provider=identity_provider,
            users=users,
            avatar_storage=avatar_storage,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def delete_avatar_interactor(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        avatar_storage: AvatarStorage,
        transaction_manager: TransactionManager,
    ) -> DeleteAvatarInteractor:
        return DeleteAvatarInteractor(
            identity_provider=identity_provider,
            users=users,
            avatar_storage=avatar_storage,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def update_profile_interactor(
        self,
        identity_provider: IdentityProvider,
        users: UserRepository,
        transaction_manager: TransactionManager,
    ) -> UpdateProfileInteractor:
        return UpdateProfileInteractor(
            identity_provider=identity_provider,
            users=users,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_user_summaries_interactor(
        self,
        users: UserRepository,
        identities: IdentityRepository,
        transaction_manager: TransactionManager,
    ) -> GetUserSummariesInteractor:
        return GetUserSummariesInteractor(
            users=users,
            identities=identities,
            transaction_manager=transaction_manager,
        )

from dishka import Provider, Scope, provide
from fastapi import Request

from core.identity_provider import SessionTokenGetter
from modules.auth.application.interactors.authenticate_session import (
    AuthenticateSessionInteractor,
)
from modules.auth.application.interactors.get_user_by_id import GetUserByIdInteractor
from modules.auth.application.interactors.get_user_summaries import (
    GetUserSummariesInteractor,
)
from modules.auth.application.interactors.search_users import SearchUsersInteractor
from modules.auth.presentation.facade import AuthFacade
from modules.auth.presentation.http.token_getter import HTTPBearerTokenGetter


class AuthPresentationProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def auth_facade(
        self,
        authenticate_session: AuthenticateSessionInteractor,
        get_user_by_id: GetUserByIdInteractor,
        search_users: SearchUsersInteractor,
        get_user_summaries: GetUserSummariesInteractor,
    ) -> AuthFacade:
        return AuthFacade(
            authenticate_session=authenticate_session,
            get_user_by_id=get_user_by_id,
            search_users=search_users,
            get_user_summaries=get_user_summaries,
        )

    @provide(scope=Scope.REQUEST)
    def session_token_getter(self, request: Request) -> SessionTokenGetter:
        return HTTPBearerTokenGetter(request)

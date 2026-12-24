from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncConnection

from core.database.transaction_manager import TransactionManager
from core.identity_provider import IdentityProvider
from modules.auth.presentation.facade import AuthFacade
from modules.chats.application.interactors.create_group_chat import (
    CreateGroupChatInteractor,
)
from modules.chats.application.interactors.get_chat import GetChatInteractor
from modules.chats.application.interactors.list_chats import ListChatsInteractor
from modules.chats.application.interactors.list_messages import ListMessagesInteractor
from modules.chats.application.interactors.open_direct_chat import (
    OpenDirectChatInteractor,
)
from modules.chats.application.interactors.send_message import SendMessageInteractor
from modules.chats.infrastructure.repositories import (
    ChatMemberRepository,
    ChatRepository,
    MessageRepository,
    SqlAlchemyChatMemberRepository,
    SqlAlchemyChatRepository,
    SqlAlchemyMessageRepository,
)


class ChatsInfrastructureProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def chat_repository(self, connection: AsyncConnection) -> ChatRepository:
        return SqlAlchemyChatRepository(connection)

    @provide(scope=Scope.REQUEST)
    def chat_member_repository(self, connection: AsyncConnection) -> ChatMemberRepository:
        return SqlAlchemyChatMemberRepository(connection)

    @provide(scope=Scope.REQUEST)
    def message_repository(self, connection: AsyncConnection) -> MessageRepository:
        return SqlAlchemyMessageRepository(connection)

    @provide(scope=Scope.REQUEST)
    def open_direct_chat_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> OpenDirectChatInteractor:
        return OpenDirectChatInteractor(
            identity_provider=identity_provider,
            chats=chats,
            members=members,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def create_group_chat_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> CreateGroupChatInteractor:
        return CreateGroupChatInteractor(
            identity_provider=identity_provider,
            chats=chats,
            members=members,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def get_chat_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> GetChatInteractor:
        return GetChatInteractor(
            identity_provider=identity_provider,
            chats=chats,
            members=members,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_chats_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        messages: MessageRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> ListChatsInteractor:
        return ListChatsInteractor(
            identity_provider=identity_provider,
            chats=chats,
            messages=messages,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def list_messages_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        messages: MessageRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> ListMessagesInteractor:
        return ListMessagesInteractor(
            identity_provider=identity_provider,
            chats=chats,
            members=members,
            messages=messages,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

    @provide(scope=Scope.REQUEST)
    def send_message_interactor(
        self,
        identity_provider: IdentityProvider,
        chats: ChatRepository,
        members: ChatMemberRepository,
        messages: MessageRepository,
        auth_facade: AuthFacade,
        transaction_manager: TransactionManager,
    ) -> SendMessageInteractor:
        return SendMessageInteractor(
            identity_provider=identity_provider,
            chats=chats,
            members=members,
            messages=messages,
            auth_facade=auth_facade,
            transaction_manager=transaction_manager,
        )

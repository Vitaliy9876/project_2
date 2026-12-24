from dishka import Provider, Scope, provide

from modules.chats.application.interactors.get_chat import GetChatInteractor
from modules.chats.presentation.facade import ChatsFacade


class ChatsPresentationProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def chats_facade(self, get_chat: GetChatInteractor) -> ChatsFacade:
        return ChatsFacade(get_chat=get_chat)

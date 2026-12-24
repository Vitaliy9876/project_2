from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, Response, status

from modules.friends.application.interactors.accept_request import (
    AcceptFriendRequestDTO,
    AcceptFriendRequestInteractor,
)
from modules.friends.application.interactors.cancel_request import (
    CancelFriendRequestDTO,
    CancelFriendRequestInteractor,
)
from modules.friends.application.interactors.decline_request import (
    DeclineFriendRequestDTO,
    DeclineFriendRequestInteractor,
)
from modules.friends.application.interactors.get_friendship_status import (
    GetFriendshipStatusDTO,
    GetFriendshipStatusInteractor,
)
from modules.friends.application.interactors.list_friends import (
    ListFriendsDTO,
    ListFriendsInteractor,
)
from modules.friends.application.interactors.list_requests import (
    ListFriendRequestsDTO,
    ListFriendRequestsInteractor,
)
from modules.friends.application.interactors.remove_friend import (
    RemoveFriendDTO,
    RemoveFriendInteractor,
)
from modules.friends.application.interactors.send_request import (
    SendFriendRequestDTO,
    SendFriendRequestInteractor,
)
from modules.friends.presentation.http.schemas import (
    FriendListResponse,
    FriendRequestCreatedResponse,
    FriendRequestListResponse,
    FriendRequestResponse,
    FriendResponse,
    FriendshipStatusResponse,
    FriendUserResponse,
    SendFriendRequestRequest,
)

router = APIRouter(prefix="/friends", tags=["friends"])


def _friend_user(
    user_id: UUID,
    display_name: str,
    identity_type: str,
    avatar_url: str | None = None,
) -> FriendUserResponse:
    return FriendUserResponse(
        user_id=user_id,
        display_name=display_name,
        identity_type=identity_type,
        avatar_url=avatar_url,
    )


@router.get(
    "",
    response_model=FriendListResponse,
    summary="Список друзей текущего пользователя",
)
@inject
async def list_friends(
    interactor: FromDishka[ListFriendsInteractor],
) -> FriendListResponse:
    friends = await interactor.execute(ListFriendsDTO())
    return FriendListResponse(
        items=[
            FriendResponse(
                friendship_id=friend.friendship_id,
                user=_friend_user(
                    friend.user_id,
                    friend.display_name,
                    friend.identity_type,
                    friend.avatar_url,
                ),
                since=friend.since,
            )
            for friend in friends
        ]
    )


@router.post(
    "/requests",
    response_model=FriendRequestCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Отправить заявку в друзья",
)
@inject
async def send_friend_request(
    payload: SendFriendRequestRequest,
    interactor: FromDishka[SendFriendRequestInteractor],
) -> FriendRequestCreatedResponse:
    result = await interactor.execute(SendFriendRequestDTO(addressee_id=payload.user_id))
    return FriendRequestCreatedResponse(
        id=result.friendship_id,
        user=_friend_user(
            result.user_id,
            result.display_name,
            result.identity_type,
            result.avatar_url,
        ),
        status=result.status,
        created_at=result.created_at,
    )


@router.get(
    "/requests/incoming",
    response_model=FriendRequestListResponse,
    summary="Входящие заявки в друзья",
)
@inject
async def list_incoming_requests(
    interactor: FromDishka[ListFriendRequestsInteractor],
) -> FriendRequestListResponse:
    requests = await interactor.execute(ListFriendRequestsDTO(direction="incoming"))
    return FriendRequestListResponse(
        items=[
            FriendRequestResponse(
                id=request.request_id,
                user=_friend_user(
                    request.user_id,
                    request.display_name,
                    request.identity_type,
                    request.avatar_url,
                ),
                created_at=request.created_at,
            )
            for request in requests
        ]
    )


@router.get(
    "/requests/outgoing",
    response_model=FriendRequestListResponse,
    summary="Исходящие заявки в друзья",
)
@inject
async def list_outgoing_requests(
    interactor: FromDishka[ListFriendRequestsInteractor],
) -> FriendRequestListResponse:
    requests = await interactor.execute(ListFriendRequestsDTO(direction="outgoing"))
    return FriendRequestListResponse(
        items=[
            FriendRequestResponse(
                id=request.request_id,
                user=_friend_user(
                    request.user_id,
                    request.display_name,
                    request.identity_type,
                    request.avatar_url,
                ),
                created_at=request.created_at,
            )
            for request in requests
        ]
    )


@router.post(
    "/requests/{request_id}/accept",
    response_model=FriendResponse,
    summary="Принять входящую заявку в друзья",
)
@inject
async def accept_friend_request(
    request_id: UUID,
    interactor: FromDishka[AcceptFriendRequestInteractor],
) -> FriendResponse:
    result = await interactor.execute(AcceptFriendRequestDTO(request_id=request_id))
    return FriendResponse(
        friendship_id=result.friendship_id,
        user=_friend_user(
            result.user_id,
            result.display_name,
            result.identity_type,
            result.avatar_url,
        ),
        since=result.since,
    )


@router.post(
    "/requests/{request_id}/decline",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Отклонить входящую заявку в друзья",
)
@inject
async def decline_friend_request(
    request_id: UUID,
    interactor: FromDishka[DeclineFriendRequestInteractor],
) -> Response:
    await interactor.execute(DeclineFriendRequestDTO(request_id=request_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/requests/{request_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Отменить свою исходящую заявку",
)
@inject
async def cancel_friend_request(
    request_id: UUID,
    interactor: FromDishka[CancelFriendRequestInteractor],
) -> Response:
    await interactor.execute(CancelFriendRequestDTO(request_id=request_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/status/{user_id}",
    response_model=FriendshipStatusResponse,
    summary="Статус дружбы с пользователем",
)
@inject
async def get_friendship_status(
    user_id: UUID,
    interactor: FromDishka[GetFriendshipStatusInteractor],
) -> FriendshipStatusResponse:
    result = await interactor.execute(GetFriendshipStatusDTO(user_id=user_id))
    return FriendshipStatusResponse(
        user_id=result.user_id,
        status=result.status,
        friendship_id=result.friendship_id,
        since=result.since,
    )


@router.delete(
    "/{friend_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить пользователя из друзей",
)
@inject
async def remove_friend(
    friend_id: UUID,
    interactor: FromDishka[RemoveFriendInteractor],
) -> Response:
    await interactor.execute(RemoveFriendDTO(friend_id=friend_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

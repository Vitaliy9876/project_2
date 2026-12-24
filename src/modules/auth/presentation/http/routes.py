from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, Query, Request, Response, status

from modules.auth.application.interactors.delete_avatar import (
    DeleteAvatarDTO,
    DeleteAvatarInteractor,
)
from modules.auth.application.interactors.get_current_user import (
    GetCurrentUserDTO,
    GetCurrentUserInteractor,
)
from modules.auth.application.interactors.get_user_profile import (
    GetUserProfileDTO,
    GetUserProfileInteractor,
)
from modules.auth.application.interactors.login import LoginDTO, LoginInteractor
from modules.auth.application.interactors.logout import LogoutDTO, LogoutInteractor
from modules.auth.application.interactors.register import RegisterDTO, RegisterInteractor
from modules.auth.application.interactors.search_users import (
    SearchUsersDTO,
    SearchUsersInteractor,
)
from modules.auth.application.interactors.update_profile import (
    UpdateProfileDTO,
    UpdateProfileInteractor,
)
from modules.auth.application.interactors.upload_avatar import (
    UploadAvatarDTO,
    UploadAvatarInteractor,
)
from modules.auth.presentation.http.schemas import (
    AvatarResponse,
    CurrentUserResponse,
    IdentityResponse,
    LoginRequest,
    LoginResponse,
    LoginUserResponse,
    ProfileUpdateResponse,
    PublicUserResponse,
    RegisterRequest,
    RegisterResponse,
    UpdateProfileRequest,
    UserSearchItemResponse,
    UserSearchResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация по email, телефону или логину",
)
@inject
async def register(
    payload: RegisterRequest,
    interactor: FromDishka[RegisterInteractor],
) -> RegisterResponse:
    result = await interactor.execute(
        RegisterDTO(
            identity_type=payload.identity_type,
            identifier=payload.identifier,
            password=payload.password,
            display_name=payload.display_name,
        )
    )
    return RegisterResponse(
        user_id=result.user_id,
        status=result.status,
        identity_type=result.identity_type,
        identifier=result.identifier,
    )


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Вход и выдача bearer-токена сессии",
)
@inject
async def login(
    payload: LoginRequest,
    interactor: FromDishka[LoginInteractor],
) -> LoginResponse:
    result = await interactor.execute(
        LoginDTO(identifier=payload.identifier, password=payload.password)
    )
    return LoginResponse(
        access_token=result.session_token,
        token_type="bearer",
        user=LoginUserResponse(
            id=result.user.id,
            status=result.user.status,
            created_at=result.user.created_at,
            display_name=result.user.display_name,
            avatar_url=result.user.avatar_url,
        ),
        expires_at=result.expires_at,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Выход и удаление серверной сессии",
)
@inject
async def logout(
    interactor: FromDishka[LogoutInteractor],
) -> Response:
    await interactor.execute(LogoutDTO())
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    summary="Текущий пользователь и его идентификаторы",
)
@inject
async def get_current_user(
    interactor: FromDishka[GetCurrentUserInteractor],
) -> CurrentUserResponse:
    result = await interactor.execute(GetCurrentUserDTO())
    return CurrentUserResponse(
        user_id=result.user_id,
        status=result.status,
        created_at=result.created_at,
        display_name=result.display_name,
        avatar_url=result.avatar_url,
        identities=[
            IdentityResponse(
                identity_type=identity.identity_type,
                identifier=identity.identifier,
            )
            for identity in result.identities
        ],
    )


@router.patch(
    "/me",
    response_model=ProfileUpdateResponse,
    summary="Изменить имя в профиле",
)
@inject
async def update_profile(
    payload: UpdateProfileRequest,
    interactor: FromDishka[UpdateProfileInteractor],
) -> ProfileUpdateResponse:
    result = await interactor.execute(UpdateProfileDTO(display_name=payload.display_name))
    return ProfileUpdateResponse(
        display_name=result.display_name,
        avatar_url=result.avatar_url,
    )


@router.post(
    "/me/avatar",
    response_model=AvatarResponse,
    summary="Загрузить фото профиля (тело запроса — байты JPG, PNG или WebP)",
)
@inject
async def upload_avatar(
    request: Request,
    interactor: FromDishka[UploadAvatarInteractor],
) -> AvatarResponse:
    content = await request.body()
    result = await interactor.execute(UploadAvatarDTO(content=content))
    return AvatarResponse(avatar_url=result.avatar_url)


@router.delete(
    "/me/avatar",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить фото профиля",
)
@inject
async def delete_avatar(
    interactor: FromDishka[DeleteAvatarInteractor],
) -> Response:
    await interactor.execute(DeleteAvatarDTO())
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/users/search",
    response_model=UserSearchResponse,
    summary="Поиск пользователей по имени, email, телефону или логину",
)
@inject
async def search_users(
    interactor: FromDishka[SearchUsersInteractor],
    q: str = Query(min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> UserSearchResponse:
    results = await interactor.execute(SearchUsersDTO(query=q, limit=limit))
    return UserSearchResponse(
        items=[
            UserSearchItemResponse(
                user_id=item.user_id,
                display_name=item.display_name,
                identity_type=item.identity_type,
                avatar_url=item.avatar_url,
            )
            for item in results
        ]
    )


@router.get(
    "/users/{user_id}",
    response_model=PublicUserResponse,
    summary="Публичный профиль пользователя",
)
@inject
async def get_user_profile(
    user_id: UUID,
    interactor: FromDishka[GetUserProfileInteractor],
) -> PublicUserResponse:
    result = await interactor.execute(GetUserProfileDTO(user_id=user_id))
    return PublicUserResponse(
        user_id=result.user_id,
        display_name=result.display_name,
        identity_type=result.identity_type,
        status=result.status,
        created_at=result.created_at,
        avatar_url=result.avatar_url,
    )

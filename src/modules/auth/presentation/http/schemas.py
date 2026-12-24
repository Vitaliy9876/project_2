from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    identity_type: Literal["email", "phone", "username"]
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=256)
    display_name: str | None = Field(default=None, max_length=80)


class RegisterResponse(BaseModel):
    user_id: UUID
    status: str
    identity_type: str
    identifier: str


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=256)


class LoginUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    created_at: datetime
    display_name: str | None = None
    avatar_url: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: LoginUserResponse
    expires_at: datetime


class IdentityResponse(BaseModel):
    identity_type: str
    identifier: str


class CurrentUserResponse(BaseModel):
    user_id: UUID
    status: str
    created_at: datetime
    display_name: str | None = None
    avatar_url: str | None = None
    identities: list[IdentityResponse]


class UserSearchItemResponse(BaseModel):
    user_id: UUID
    display_name: str
    identity_type: str
    avatar_url: str | None = None


class UserSearchResponse(BaseModel):
    items: list[UserSearchItemResponse]


class PublicUserResponse(BaseModel):
    user_id: UUID
    display_name: str
    identity_type: str
    status: str
    created_at: datetime
    avatar_url: str | None = None


class AvatarResponse(BaseModel):
    avatar_url: str


class UpdateProfileRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)


class ProfileUpdateResponse(BaseModel):
    display_name: str | None
    avatar_url: str | None

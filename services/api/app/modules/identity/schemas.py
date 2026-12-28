import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, SecretStr

from app.modules.identity.models import Role, UserStatus

PASSWORD_MIN = 12
PASSWORD_MAX = 128

Email = Annotated[EmailStr, AfterValidator(lambda v: v.strip().lower())]


class LoginRequest(BaseModel):
    email: Email
    password: SecretStr = Field(min_length=1, max_length=PASSWORD_MAX)


class RegisterRequest(BaseModel):
    email: Email
    password: SecretStr = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)


class PasswordChange(BaseModel):
    current_password: SecretStr = Field(min_length=1, max_length=PASSWORD_MAX)
    new_password: SecretStr = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)


class AccountDeletion(BaseModel):
    password: SecretStr = Field(min_length=1, max_length=PASSWORD_MAX)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: Role
    created_at: datetime


class AdminUserOut(UserOut):
    status: UserStatus


class AdminUserPage(BaseModel):
    items: list[AdminUserOut]
    total: int
    limit: int
    offset: int


class SessionOut(BaseModel):
    id: uuid.UUID
    user_agent: str
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    current: bool

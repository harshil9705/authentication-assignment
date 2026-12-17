from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Email, Name, NewPassword, OpaqueToken


class RegisterRequest(BaseModel):
    name: Name
    email: Email
    password: NewPassword


class LoginRequest(BaseModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: OpaqueToken


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds.")


class VerifyEmailRequest(BaseModel):
    token: OpaqueToken


class ForgotPasswordRequest(BaseModel):
    email: Email


class ResetPasswordRequest(BaseModel):
    token: OpaqueToken
    new_password: NewPassword

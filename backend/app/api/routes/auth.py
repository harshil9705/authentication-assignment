from fastapi import APIRouter, Depends, status

from app.api.deps import get_auth_service, get_client_ip, get_current_user
from app.api.responses import error_responses
from app.models import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.schemas.common import MessageResponse
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService, TokenPair

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(tokens: TokenPair) -> TokenResponse:
    return TokenResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=tokens.expires_in,
    )


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
    responses=error_responses(409, 422),
    summary="Create an account and send a verification email",
)
def register(body: RegisterRequest, auth: AuthService = Depends(get_auth_service)) -> UserResponse:
    user = auth.register(body.name, body.email, body.password)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses=error_responses(401, 422, 429),
    summary="Exchange email and password for an access + refresh token pair",
)
def login(
    body: LoginRequest,
    client_ip: str = Depends(get_client_ip),
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return _token_response(auth.login(body.email, body.password, client_ip))


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses=error_responses(401, 422),
    summary="Rotate a refresh token and get a new access token",
)
def refresh(
    body: RefreshTokenRequest, auth: AuthService = Depends(get_auth_service)
) -> TokenResponse:
    return _token_response(auth.refresh(body.refresh_token))


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(422),
    summary="Revoke a refresh token",
)
def logout(body: RefreshTokenRequest, auth: AuthService = Depends(get_auth_service)) -> None:
    auth.logout(body.refresh_token)


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    responses=error_responses(400, 422),
    summary="Confirm an email address using the token from the verification link",
)
def verify_email(
    body: VerifyEmailRequest, auth: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    auth.verify_email(body.token)
    return MessageResponse(message="Your email address has been verified.")


@router.post(
    "/verify-email/resend",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=MessageResponse,
    responses=error_responses(401, 409),
    summary="Send a new verification email to the current user",
)
def resend_verification_email(
    user: User = Depends(get_current_user), auth: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    auth.resend_verification_email(user)
    return MessageResponse(message="A new verification email has been sent.")


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=MessageResponse,
    responses=error_responses(422),
    summary="Email a password-reset link (same response whether or not the account exists)",
)
def forgot_password(
    body: ForgotPasswordRequest, auth: AuthService = Depends(get_auth_service)
) -> MessageResponse:
    auth.request_password_reset(body.email)
    return MessageResponse(
        message="If an account exists for that email, a password reset link has been sent."
    )


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(400, 422),
    summary="Set a new password using the token from the reset link; ends all sessions",
)
def reset_password(
    body: ResetPasswordRequest, auth: AuthService = Depends(get_auth_service)
) -> None:
    auth.reset_password(body.token, body.new_password)

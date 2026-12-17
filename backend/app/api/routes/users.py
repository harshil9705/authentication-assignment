from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_user_service, require_admin, require_verified_user
from app.api.responses import error_responses
from app.models import User
from app.schemas.user import UpdateProfileRequest, UserListResponse, UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    responses=error_responses(401),
    summary="Get the current user's profile",
)
def get_me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.patch(
    "/me",
    response_model=UserResponse,
    responses=error_responses(401, 403, 422),
    summary="Update the current user's profile (requires a verified email)",
)
def update_me(
    body: UpdateProfileRequest,
    user: User = Depends(require_verified_user),
    users: UserService = Depends(get_user_service),
) -> UserResponse:
    return UserResponse.model_validate(users.update_profile(user, body.name))


@router.get(
    "",
    response_model=UserListResponse,
    responses=error_responses(401, 403, 422),
    summary="List all users (admin only)",
)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_admin),
    users: UserService = Depends(get_user_service),
) -> UserListResponse:
    items, total = users.list_users(page, page_size)
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
    )

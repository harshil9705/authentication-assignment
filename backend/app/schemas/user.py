import uuid
from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from app.models import UserRole
from app.schemas.common import Name


class UserResponse(BaseModel):
    """Public view of a user. Deliberately excludes password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: UserRole
    email_verified: bool = Field(
        validation_alias=AliasChoices("is_email_verified", "email_verified")
    )
    created_at: datetime
    updated_at: datetime


class UpdateProfileRequest(BaseModel):
    name: Name


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int

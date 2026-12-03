from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    country_code: str
    status: str
    stage: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    status: str
    organization_id: UUID | None


class LoginResponse(BaseModel):
    user: UserResponse
    csrf_token: str


class MeResponse(BaseModel):
    user: UserResponse
    organization: OrganizationResponse | None


class InternalRegisterRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    country_code: str = Field(default="ID", min_length=2, max_length=2)
    website_url: str | None = Field(default=None, max_length=2048)


class InternalRegisterResponse(BaseModel):
    user_id: UUID
    organization_id: UUID
    email: str
    role: str


class InternalRollbackRequest(BaseModel):
    user_id: UUID

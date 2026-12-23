from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import ApplicationStatus


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=200)
    notes: str | None = None


class CompanyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    website: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=200)
    notes: str | None = None


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    website: str | None
    location: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ApplicationCreate(BaseModel):
    company_id: int
    role_title: str = Field(min_length=1, max_length=200)
    job_url: str | None = Field(default=None, max_length=1000)
    source: str | None = Field(default=None, max_length=100)
    status: ApplicationStatus = ApplicationStatus.SAVED
    applied_date: date | None = None
    deadline: date | None = None
    salary_range: str | None = Field(default=None, max_length=100)
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    company_id: int | None = None
    role_title: str | None = Field(
        default=None, min_length=1, max_length=200
    )
    job_url: str | None = Field(default=None, max_length=1000)
    source: str | None = Field(default=None, max_length=100)
    status: ApplicationStatus | None = None
    applied_date: date | None = None
    deadline: date | None = None
    salary_range: str | None = Field(default=None, max_length=100)
    notes: str | None = None


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    role_title: str
    job_url: str | None
    source: str | None
    status: ApplicationStatus
    applied_date: date | None
    deadline: date | None
    salary_range: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime



class ApplicationPage(BaseModel):
    items: list[ApplicationResponse]
    total: int
    limit: int
    offset: int


class StatusUpdate(BaseModel):
    status: ApplicationStatus


class StatusEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    old_status: ApplicationStatus | None
    new_status: ApplicationStatus
    changed_at: datetime

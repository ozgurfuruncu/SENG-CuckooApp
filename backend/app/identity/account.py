from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import JSON, Column, MetaData, String, Table, Text


class Role(StrEnum):
    EMPLOYER = "EMPLOYER"
    TASK_TAKER = "TASK_TAKER"


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, json_schema_extra={"writeOnly": True})
    role: Role
    operatingCity: str | None = Field(default=None, min_length=2, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(json_schema_extra={"writeOnly": True})


class Profile(BaseModel):
    id: str
    role: Role
    operatingCity: str | None = None
    occupation: str | None = None
    skills: list[str] = Field(default_factory=list)
    selfDeclared: Literal[True]


class ProfileUpdate(BaseModel):
    operating_city: str | None = Field(default=None, min_length=2, max_length=100, alias="operatingCity")
    occupation: str | None = Field(default=None, max_length=100)
    skills: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=10)

    @field_validator("operating_city", mode="before")
    @classmethod
    def trim_operating_city(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class AccessToken(BaseModel):
    accessToken: str
    tokenType: Literal["bearer"]


accounts = Table(
    "accounts",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("email", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", String(10), nullable=False),
    Column("operating_city", String(100)),
    Column("occupation", String(100)),
    Column("skills", JSON, nullable=False, server_default="[]"),
)

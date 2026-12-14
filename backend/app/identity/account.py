from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, WithJsonSchema, model_validator
from sqlalchemy import JSON, Column, MetaData, String, Table, Text


class Role(StrEnum):
    EMPLOYER = "EMPLOYER"
    TASK_TAKER = "TASK_TAKER"


def trim_operating_city(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


OperatingCity = Annotated[str, Field(min_length=2, max_length=100), BeforeValidator(trim_operating_city)]
# The request schema checks the trimmed length while accepting surrounding whitespace.
RegistrationCity = Annotated[OperatingCity, WithJsonSchema({
    "type": "string",
    "pattern": r"^\s*\S[\s\S]{0,98}\S\s*$",
}, mode="validation")]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "if": {"properties": {"role": {"const": "TASK_TAKER"}}},
        "then": {"required": ["operatingCity"], "properties": {"operatingCity": {"type": "string"}}},
    })

    email: EmailStr
    password: str = Field(min_length=8, json_schema_extra={"writeOnly": True})
    role: Role
    operatingCity: RegistrationCity | None = Field(
        default=None, description="Required for task takers at signup. Trimmed before the 2–100 character check.",
    )

    @model_validator(mode="after")
    def require_task_taker_city(self) -> Self:
        if self.role == Role.TASK_TAKER and self.operatingCity is None:
            raise ValueError("Task takers must supply an operating city")
        return self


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
    operating_city: OperatingCity | None = Field(default=None, alias="operatingCity")
    occupation: str | None = Field(default=None, max_length=100)
    skills: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=10)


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

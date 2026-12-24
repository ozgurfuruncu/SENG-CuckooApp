"""Public self profile and validated pilot catalogues."""

from typing import Annotated, Literal, get_args
from unicodedata import category, normalize

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator, model_validator
from sqlalchemy import JSON, Column, LargeBinary, MetaData, String, Table, Text, and_, func, select

City = Literal["Ankara", "İstanbul", "İzmir", "Bursa", "Antalya"]
CITIES = get_args(City)
ActiveRole = Literal["CREATE", "TAKE"]
Preference = Literal["CREATE", "TAKE", "BOTH"]
Occupation = Literal["Fotoğrafçı", "Mağaza çalışanı", "E-ticaret uzmanı", "Saha çalışanı", "Öğrenci", "Diğer"]
Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[^\p{C}]+$")]
PreferredTaskType = Literal["VEHICLE_PHOTO_CHECK", "STOREFRONT_PHOTO", "PRODUCT_PHOTO"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\p{C}]+$")]
Password = Annotated[str, Field(min_length=8, json_schema_extra={"writeOnly": True})]


class RoleChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activeRole: ActiveRole


class LoginRequest(RoleChange):
    email: EmailStr
    password: str = Field(json_schema_extra={"writeOnly": True})


class RegisterRequest(LoginRequest):
    firstName: Name
    lastName: Name
    operatingCity: City
    preference: Preference = "BOTH"
    invitationToken: str
    password: Password


class RecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str
    password: Password


class PersonalDetails(BaseModel):
    firstName: str | None
    lastName: str | None
    operatingCity: City | None
    hasAvatar: bool


class IdentityChoice(PersonalDetails):
    activeRole: ActiveRole


class Profile(PersonalDetails):
    id: str
    email: str
    preference: Preference
    occupation: str | None
    skills: list[str]
    preferredTaskTypes: list[PreferredTaskType]
    description: str
    identityChoices: list[IdentityChoice] = Field(default_factory=list)
    selfDeclared: Literal[True]


class RoleDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str = Field(default="", max_length=1000)
    occupation: Occupation | None = None
    skills: list[Skill] = Field(default_factory=list, max_length=10, json_schema_extra={"uniqueItems": True})
    preferred_task_types: list[PreferredTaskType] = Field(
        default_factory=list, alias="preferredTaskTypes", max_length=3, json_schema_extra={"uniqueItems": True},
    )

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        if any(category(c) == "Cc" and c not in "\r\n\t" for c in value):
            raise ValueError("Invalid character")
        # Ignore whitespace and invisible formatting when checking the enrollment prerequisite.
        return value.strip() if any(c.isprintable() and not c.isspace() for c in value) else ""

    @field_validator("skills")
    @classmethod
    def unique_skills(cls, value):
        tags = [normalize("NFC", " ".join(tag.split())) for tag in value]
        lowered = {tag.replace("İ", "i").replace("I", "ı").lower() for tag in tags}
        if len(lowered) != len(tags):
            raise ValueError("Skills must be unique")
        return tags

    @field_validator("preferred_task_types")
    @classmethod
    def unique_types(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Preferred task types must be unique")
        return value

    def includes_taker_fields(self):
        return bool(self.model_fields_set & {"skills", "occupation", "preferred_task_types"})


class RoleRegistration(RoleChange, RoleDetails):
    @model_validator(mode="after")
    def check_role(self):
        if self.activeRole != "TAKE" and self.includes_taker_fields():
            raise ValueError("These fields are specific to takers")
        return self


class ProfileUpdate(RoleDetails):
    # Omitting these fields is allowed. Sending explicit null only clears occupation.
    first_name: Name = Field(default=None, alias="firstName")
    last_name: Name = Field(default=None, alias="lastName")
    operating_city: City = Field(default=None, alias="operatingCity")
    preference: Preference = Field(default=None)
    identity_source: ActiveRole = Field(default=None, alias="identitySource")

    @model_validator(mode="after")
    def standalone_choice(self):
        if self.identity_source and len(self.model_fields_set) != 1:
            raise ValueError("Choose an identity before making other changes")
        return self


class Session(RoleChange):
    registeredRoles: list[ActiveRole] = Field(min_length=1, max_length=2, json_schema_extra={"uniqueItems": True})
    profile: Profile
    csrfToken: str


accounts = Table(
    "accounts",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("email", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("preference", String(6), nullable=False),
    Column("legacy_city", String(100)),
    Column("first_name", String(80)),
    Column("last_name", String(80)),
    Column("operating_city", String(100)),
    Column("avatar", LargeBinary),
)

profiles = Table(
    "role_profiles", accounts.metadata,
    Column("account_id", String(32), primary_key=True),
    Column("role", String(6), primary_key=True),
    Column("description", String(1000), nullable=False, server_default=""),
    Column("preferred_task_types", JSON, nullable=False, server_default="[]"),
    Column("occupation", String(100)),
    Column("skills", JSON, nullable=False, server_default="[]"),
)

choices = Table(
    "identity_choices", accounts.metadata,
    Column("account_id", String(32), primary_key=True),
    Column("role", String(6), primary_key=True),
    Column("first_name", String(80)),
    Column("last_name", String(80)),
    Column("operating_city", String(100)),
    Column("avatar", LargeBinary),
)

# Pending conflicts retain the old per-role view until the owner explicitly chooses.
# No credential or image bytes appear in projections consumed by other modules.
identity_profiles = select(
    profiles,
    *(func.coalesce(choices.c[key], accounts.c[key]).label(key)
      for key in ("first_name", "last_name", "operating_city")),
    (choices.c.avatar.is_not(None) | accounts.c.avatar.is_not(None)).label("has_avatar"),
    choices.c.account_id.is_not(None).label("needs_choice"),
).select_from(profiles.join(accounts, profiles.c.account_id == accounts.c.id).outerjoin(
    choices, and_(choices.c.account_id == profiles.c.account_id, choices.c.role == profiles.c.role),
)).subquery()

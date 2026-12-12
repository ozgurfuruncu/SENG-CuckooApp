from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import Row, insert, select, update
from sqlalchemy.exc import IntegrityError

from ..foundation.problems import Problem, problem_spec
from .account import AccessToken, LoginRequest, Profile, ProfileUpdate, RegisterRequest, Role, accounts
from .security import decode_token, dummy_hash, encode_token, password_hash


router = APIRouter()
bearer = HTTPBearer(scheme_name="BearerAuth", bearerFormat="JWT", auto_error=False)
bad_request = problem_spec("Invalid request fields or input")
unauthorized = problem_spec("Authentication required or invalid")
profile_columns = (accounts.c.id, accounts.c.role, accounts.c.operating_city, accounts.c.occupation, accounts.c.skills)


def require_role(profile: Profile, expected_role: Role) -> None:
    if profile.role != expected_role:
        raise Problem(403, "FORBIDDEN", "User is not permitted to perform this operation")


def authentication_required() -> Problem:
    return Problem(401, "AUTHENTICATION_REQUIRED", "Authentication required or invalid", {"WWW-Authenticate": "Bearer"})


def profile_from_account(account: Row) -> Profile:
    return Profile(
        id=account.id, role=account.role, operatingCity=account.operating_city,
        occupation=account.occupation, skills=account.skills, selfDeclared=True,
    )


def current_profile(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Profile:
    if credentials is None:
        raise authentication_required()
    try:
        account_id = decode_token(credentials.credentials, request.app.state.signing_key)
    except InvalidTokenError as exc:
        raise authentication_required() from exc
    with request.app.state.database_engine.connect() as connection:
        account = connection.execute(
            select(*profile_columns).where(accounts.c.id == account_id),
        ).one_or_none()
    if account is None:
        raise authentication_required()
    return profile_from_account(account)


@router.post(
    "/auth/register", tags=["Authentication"], operation_id="registerUser",
    summary="Create an account with an initial role", status_code=201, response_description="Account created",
    responses={400: bad_request, 409: problem_spec("Domain conflict or invalid lifecycle transition")},
    openapi_extra={"security": []},
)
def register(request: Request, body: RegisterRequest) -> Profile:
    account_id = uuid4().hex
    email = body.email.casefold()
    encoded_password = password_hash.hash(body.password)
    engine = request.app.state.database_engine
    try:
        with engine.begin() as connection:
            connection.execute(insert(accounts).values(
                id=account_id, email=email, password_hash=encoded_password,
                role=body.role, operating_city=body.operatingCity,
            ))
    except IntegrityError as exc:
        with engine.connect() as connection:
            if connection.scalar(select(accounts.c.id).where(accounts.c.email == email)) is None:
                raise
        raise Problem(409, "EMAIL_ALREADY_REGISTERED", "Email already registered") from exc
    return Profile(id=account_id, role=body.role, operatingCity=body.operatingCity, selfDeclared=True)


@router.post(
    "/auth/login", tags=["Authentication"], operation_id="createSession",
    summary="Authenticate a user for the demo platform", response_description="Authentication successful",
    responses={400: bad_request, 401: unauthorized}, openapi_extra={"security": []},
)
def login(request: Request, body: LoginRequest) -> AccessToken:
    with request.app.state.database_engine.connect() as connection:
        account = connection.execute(
            select(accounts.c.id, accounts.c.password_hash).where(accounts.c.email == body.email.casefold()),
        ).one_or_none()
    valid = password_hash.verify(body.password, account.password_hash if account is not None else dummy_hash)
    if not valid or account is None:
        raise Problem(401, "INVALID_CREDENTIALS", "Invalid credentials")
    return AccessToken(accessToken=encode_token(account.id, request.app.state.signing_key), tokenType="bearer")


@router.get(
    "/me", tags=["Profiles"], operation_id="getMyProfile",
    summary="Get authenticated user profile", response_description="Current profile",
    responses={401: unauthorized},
)
def get_me(profile: Annotated[Profile, Depends(current_profile)]) -> Profile:
    return profile


@router.patch(
    "/me", tags=["Profiles"], operation_id="updateMyProfile",
    summary="Update operating city and optional self-declared attributes",
    description="Occupation and skill tags are self-declared and not verified credentials.",
    response_description="Updated profile", responses={400: bad_request, 401: unauthorized},
)
def update_me(request: Request, profile: Annotated[Profile, Depends(current_profile)], body: ProfileUpdate) -> Profile:
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        return profile
    with request.app.state.database_engine.begin() as connection:
        account = connection.execute(
            update(accounts).where(accounts.c.id == profile.id).values(**changes).returning(*profile_columns),
        ).one_or_none()
    if account is None:
        raise authentication_required()
    return profile_from_account(account)

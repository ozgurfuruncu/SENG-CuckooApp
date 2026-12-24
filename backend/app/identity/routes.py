from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie
from sqlalchemy import and_, delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from ..foundation.problems import Problem, problem_spec
from .account import (
    ActiveRole, LoginRequest, Profile, ProfileUpdate, RecoveryRequest, RegisterRequest, RoleChange, RoleRegistration,
    Session, accounts, choices, identity_profiles, profiles,
)
from .avatar import may_view_avatar, read_avatar
from .security import (
    IDLE_WINDOW, check_csrf, check_origin, cookie_name, csrf_token, digest, dummy_hash, password_hash, redeem,
    revoke_current, rotate_role, sessions, start_session,
)

bad_request = problem_spec("Invalid request fields or input")
unauthorized = problem_spec("Authentication required or invalid")
router = APIRouter(responses={
    400: bad_request, 401: unauthorized, 403: problem_spec("Operation not permitted"),
    404: problem_spec("Resource not found"), 409: problem_spec("Conflict"),
})
cookie = APIKeyCookie(name="__Host-cuckoo", scheme_name="Session", auto_error=False)
public = {"security": []}
details = identity_profiles.c
profile_query = select(
    accounts.c.id, accounts.c.email, accounts.c.preference,
    details.first_name.label("firstName"), details.last_name.label("lastName"),
    details.operating_city.label("operatingCity"), details.occupation, details.skills,
    details.description, details.preferred_task_types.label("preferredTaskTypes"),
    details.has_avatar.label("hasAvatar"), details.needs_choice, details.role.label("profile_role"),
).join_from(accounts, identity_profiles, details.account_id == accounts.c.id)


def private_profile(connection, row) -> Profile:
    fields = dict(row)
    # The 0010 upgrade copied legacy taker attributes to some CREATE rows.
    if fields.pop("profile_role") == "CREATE":
        fields.update(occupation=None, skills=[], preferredTaskTypes=[])
    if fields.pop("needs_choice"):
        fields["identityChoices"] = connection.execute(select(
            choices.c.role.label("activeRole"), choices.c.first_name.label("firstName"),
            choices.c.last_name.label("lastName"), choices.c.operating_city.label("operatingCity"),
            choices.c.avatar.is_not(None).label("hasAvatar"),
        ).where(choices.c.account_id == fields["id"]).order_by(choices.c.role)).mappings().all()
    return Profile(**fields, selfDeclared=True)


def profile_for(connection, account_id: str, role: ActiveRole) -> Profile:
    row = connection.execute(profile_query.where(
        accounts.c.id == account_id, details.role == role,
    )).mappings().one_or_none()
    if row is None:
        raise Problem(403, "ROLE_NOT_REGISTERED", "This role has no registered profile")
    return private_profile(connection, row)


def session_response(connection, profile: Profile, role: ActiveRole, csrf: str) -> Session:
    registered = connection.scalars(select(profiles.c.role).where(
        profiles.c.account_id == profile.id,
    ).order_by(profiles.c.role)).all()
    return Session(profile=profile, csrfToken=csrf, activeRole=role, registeredRoles=registered)


def authentication_required():
    return Problem(401, "AUTHENTICATION_REQUIRED", "Authentication required or invalid")


def current_profile(request: Request, response: Response, _cookie: Annotated[str | None, Depends(cookie)]) -> Profile:
    token = request.cookies.get(cookie_name(request))
    if not token:
        raise authentication_required()
    now = datetime.now(UTC)
    with request.app.state.database_engine.connect() as connection:
        account = connection.execute(profile_query.add_columns(sessions.c.active_role).join_from(
            identity_profiles, sessions, and_(sessions.c.account_id == details.account_id,
                                             sessions.c.active_role == details.role),
        ).where(
            sessions.c.digest == digest(token), sessions.c.idle_until > now, sessions.c.expires_at > now,
        )).mappings().one_or_none()
        if account is None:
            raise authentication_required()
        fields = dict(account)
        request.state.active_role = fields.pop("active_role")
        current = private_profile(connection, fields)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        check_csrf(request, token)
    response.headers["Cache-Control"] = "private, no-store"
    return current


Principal = Annotated[Profile, Depends(current_profile)]


def creator_profile(request: Request, profile: Principal) -> Profile:
    if request.state.active_role != "CREATE":
        raise Problem(403, "ROLE_REQUIRED", "Switch to the task creator role")
    return profile


def taker_profile(request: Request, profile: Principal) -> Profile:
    if request.state.active_role != "TAKE":
        raise Problem(403, "ROLE_REQUIRED", "Switch to the task taker role")
    return profile


Creator = Annotated[Profile, Depends(creator_profile)]
Taker = Annotated[Profile, Depends(taker_profile)]


@router.post("/auth/register", operation_id="registerUser", status_code=201, openapi_extra=public)
def register(request: Request, response: Response, body: RegisterRequest) -> Session:
    check_origin(request)
    email = body.email.casefold()
    encoded = password_hash.hash(body.password)
    engine = request.app.state.database_engine
    account_id = uuid4().hex
    try:
        with engine.begin() as connection:
            redeem(connection, body.invitationToken, "invite", email)
            connection.execute(insert(accounts).values(
                id=account_id, email=email, password_hash=encoded, preference=body.preference,
                first_name=body.firstName, last_name=body.lastName, operating_city=body.operatingCity,
            ))
            connection.execute(insert(profiles).values(account_id=account_id, role=body.activeRole))
            profile = profile_for(connection, account_id, body.activeRole)
            csrf = start_session(connection, request, response, account_id, body.activeRole)
            return session_response(connection, profile, body.activeRole, csrf)
    except IntegrityError as exc:
        with engine.connect() as connection:
            if connection.scalar(select(accounts.c.id).where(accounts.c.email == email)) is None:
                raise
        raise Problem(409, "EMAIL_ALREADY_REGISTERED", "Email already registered") from exc


@router.post("/auth/login", operation_id="createSession", openapi_extra=public)
def login(request: Request, response: Response, body: LoginRequest) -> Session:
    check_origin(request)
    engine = request.app.state.database_engine
    email = body.email.casefold()
    with engine.connect() as connection:
        encoded = connection.scalar(select(accounts.c.password_hash).where(accounts.c.email == email))
    if not password_hash.verify(body.password, encoded or dummy_hash) or not encoded:
        raise Problem(401, "INVALID_CREDENTIALS", "Invalid credentials")
    with engine.begin() as connection:
        # Do not start a session if recovery changed credentials during password verification.
        account_id = connection.scalar(select(accounts.c.id).where(
            accounts.c.email == email, accounts.c.password_hash == encoded,
        ).with_for_update())
        if account_id is None:
            raise Problem(401, "INVALID_CREDENTIALS", "Invalid credentials")
        profile = profile_for(connection, account_id, body.activeRole)
        csrf = start_session(connection, request, response, account_id, body.activeRole)
        return session_response(connection, profile, body.activeRole, csrf)


def activate_profile(connection, request, response, account_id, role) -> Session:
    target = profile_for(connection, account_id, role)
    csrf = rotate_role(connection, request, response, account_id, role)
    return session_response(connection, target, role, csrf)


@router.post("/auth/profiles", operation_id="registerRoleProfile", status_code=201)
def register_role_profile(request: Request, response: Response, profile: Principal, body: RoleRegistration) -> Session:
    engine = request.app.state.database_engine
    try:
        with engine.begin() as connection:
            # Serialize against profile edits, including concurrent changes to the introduction.
            connection.execute(select(accounts.c.id).where(accounts.c.id == profile.id).with_for_update())
            if connection.scalar(select(profiles.c.role).where(
                profiles.c.account_id == profile.id, profiles.c.role == body.activeRole,
            )):
                raise Problem(409, "ROLE_ALREADY_REGISTERED", "This role already has a profile")
            current = profile_for(connection, profile.id, request.state.active_role)
            if (not current.firstName or not current.lastName or not current.operatingCity
                    or (body.activeRole == "TAKE" and not current.description.strip())):
                raise Problem(409, "PROFILE_INCOMPLETE", "Complete your profile before enrolling")
            connection.execute(insert(profiles).values(
                account_id=profile.id, role=body.activeRole, **body.model_dump(exclude={"activeRole"}),
            ))
            return activate_profile(connection, request, response, profile.id, body.activeRole)
    except IntegrityError as exc:
        with engine.connect() as connection:
            if not connection.scalar(select(profiles.c.role).where(
                profiles.c.account_id == profile.id, profiles.c.role == body.activeRole,
            )):
                raise
        raise Problem(409, "ROLE_ALREADY_REGISTERED", "This role already has a profile") from exc


@router.post("/auth/role", operation_id="switchRole")
def switch_role(request: Request, response: Response, profile: Principal, body: RoleChange) -> Session:
    with request.app.state.database_engine.begin() as connection:
        return activate_profile(connection, request, response, profile.id, body.activeRole)


@router.post("/auth/recover", operation_id="recoverPassword", status_code=204, openapi_extra=public)
def recover(request: Request, body: RecoveryRequest):
    check_origin(request)
    encoded = password_hash.hash(body.password)
    with request.app.state.database_engine.begin() as connection:
        email = redeem(connection, body.token, "recover")
        user_id = connection.scalar(update(accounts).where(accounts.c.email == email)
                                    .values(password_hash=encoded).returning(accounts.c.id))
        if not user_id:
            raise Problem(403, "INVALID_TOKEN", "This credential is invalid or has expired")
        connection.execute(delete(sessions).where(sessions.c.account_id == user_id))


@router.get("/auth/session", operation_id="getSession")
def get_session(request: Request, profile: Principal) -> Session:
    csrf = csrf_token(request.cookies[cookie_name(request)])
    with request.app.state.database_engine.connect() as connection:
        return session_response(connection, profile, request.state.active_role, csrf)


@router.post("/auth/logout", operation_id="logout", status_code=204)
def logout(request: Request, response: Response, profile: Principal):
    with request.app.state.database_engine.begin() as connection:
        revoke_current(connection, request, response)


@router.post("/auth/refresh", operation_id="refreshSession", status_code=204)
def refresh(request: Request, profile: Principal):
    now = datetime.now(UTC)
    with request.app.state.database_engine.begin() as connection:
        result = connection.execute(update(sessions).where(
            sessions.c.digest == digest(request.cookies[cookie_name(request)]),
            sessions.c.idle_until > now, sessions.c.expires_at > now,
        ).values(idle_until=now + IDLE_WINDOW))
        if not result.rowcount:
            raise authentication_required()


@router.get("/me", operation_id="getMyProfile")
def get_me(profile: Principal) -> Profile:
    return profile


def save_profile(engine, profile, role, changes) -> Profile:
    if not changes:
        return profile
    with engine.begin() as connection:
        connection.execute(select(accounts.c.id).where(accounts.c.id == profile.id).with_for_update())
        source = changes.pop("identity_source", None)
        if source:
            old = connection.execute(select(
                choices.c.first_name, choices.c.last_name, choices.c.operating_city, choices.c.avatar,
            ).where(choices.c.account_id == profile.id, choices.c.role == source)).mappings().one_or_none()
            if old is None:
                raise Problem(409, "IDENTITY_ALREADY_RESOLVED", "No outstanding choice for this account")
            connection.execute(update(accounts).where(accounts.c.id == profile.id).values(**old))
            connection.execute(delete(choices).where(choices.c.account_id == profile.id))
            return profile_for(connection, profile.id, role)
        shared = {key: changes.pop(key) for key in ("first_name", "last_name", "operating_city", "avatar", "preference")
                  if key in changes}
        if shared:
            if connection.scalar(select(choices.c.role).where(choices.c.account_id == profile.id)):
                raise Problem(409, "IDENTITY_CHOICE_REQUIRED", "Choose shared details before editing them")
            connection.execute(update(accounts).where(accounts.c.id == profile.id).values(**shared))
        if changes:
            connection.execute(update(profiles).where(
                profiles.c.account_id == profile.id, profiles.c.role == role,
            ).values(**changes))
        return profile_for(connection, profile.id, role)


@router.patch("/me", operation_id="updateMyProfile")
def update_me(request: Request, profile: Principal, body: ProfileUpdate) -> Profile:
    if request.state.active_role != "TAKE" and body.includes_taker_fields():
        raise Problem(400, "INVALID_INPUT", "These fields are specific to takers")
    return save_profile(request.app.state.database_engine, profile, request.state.active_role,
                        body.model_dump(exclude_unset=True))


def avatar_response(request, viewer, subject, preview=None):
    viewer_role = request.state.active_role
    subject_role = viewer_role if viewer == subject else ("TAKE" if viewer_role == "CREATE" else "CREATE")
    with request.app.state.database_engine.connect() as connection:
        if not may_view_avatar(connection, viewer, subject, viewer_role):
            raise Problem(403, "FORBIDDEN", "Avatar access denied")
        image = connection.scalar(select(choices.c.avatar).where(
            choices.c.account_id == subject, choices.c.role == (preview or subject_role),
        ))
        if not preview and image is None:
            image = connection.scalar(select(accounts.c.avatar).where(accounts.c.id == subject))
    if not image:
        raise Problem(404, "AVATAR_NOT_FOUND", "Avatar not found")
    return Response(content=image, media_type="image/jpeg", headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


avatar_response_spec = {200: {"content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}}}}


@router.get("/me/avatar", operation_id="getMyAvatar", response_class=Response, responses=avatar_response_spec)
def get_my_avatar(request: Request, profile: Principal, identitySource: ActiveRole | None = None):
    return avatar_response(request, profile.id, profile.id, identitySource)


@router.get("/profiles/{userId}/avatar", operation_id="getAvatar", response_class=Response,
            responses=avatar_response_spec)
def get_avatar(userId: str, request: Request, profile: Principal):
    return avatar_response(request, profile.id, userId)


@router.put("/me/avatar", operation_id="putAvatar", openapi_extra={
    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
        "type": "object", "required": ["photo"], "properties": {"photo": {"type": "string", "format": "binary"}},
    }}}},
})
async def replace_avatar(request: Request, profile: Principal) -> Profile:
    photo = await read_avatar(request)
    return await run_in_threadpool(save_profile, request.app.state.database_engine, profile,
                                   request.state.active_role, {"avatar": photo})


@router.delete("/me/avatar", operation_id="deleteAvatar")
def delete_avatar(request: Request, profile: Principal) -> Profile:
    return save_profile(request.app.state.database_engine, profile, request.state.active_role, {"avatar": None})

"""Cuckoo API entry point."""

import asyncio
import os
import logging
from time import monotonic
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from .applications.conversations import router as conversation_router
from .applications.routes import router as applications_router
from .evidence.retention import maintain_evidence_retention
from .evidence.review import router as evidence_review_router
from .evidence.routes import router as evidence_router
from .foundation.database import create_database_engine
from .foundation.problems import Problem, ProblemBody, problem_response
from .identity.routes import router as identity_router
from .tasks.routes import router as tasks_router


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ok"]
    database: Literal["up"]


class HealthUnavailable(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["unavailable"]
    database: Literal["down"]


def create_app(database_engine: Engine | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_application: FastAPI):

        engine = database_engine if database_engine is not None else create_database_engine()
        api.state.database_engine = engine
        _application.state.database_engine = engine
        if database_engine is None and os.environ.get("CUCKOO_ENV") == "production":
            from .evidence.retention import maintain_private_data
            await asyncio.to_thread(maintain_private_data, engine)
        stop_retention = asyncio.Event()
        retention = (
            asyncio.create_task(maintain_evidence_retention(engine, stop_retention))
            if database_engine is None else None
        )
        try:
            yield
        finally:
            if retention is not None:
                stop_retention.set()
                try:
                    await retention
                finally:
                    engine.dispose()

    api = FastAPI(title="Cuckoo API", version="0.6.0", docs_url=None, redoc_url=None, openapi_url=None)
    api.add_exception_handler(Problem, problem_response)

    @api.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        # Never echo submitted values, arbitrary JSON keys or raw validator messages.
        known = {
            "email", "firstName", "lastName", "operatingCity", "activeRole", "password",
            "invitationToken", "occupation", "skills", "preferredTaskTypes", "title", "city", "description",
            "requiredEvidence", "budgetKurus", "requestedBy", "permissionConfirmed",
            "minBudgetKurus", "maxBudgetKurus", "privateInstructions", "notes", "photos",
        }
        problem = Problem(400, "INVALID_INPUT", "Invalid request fields or input")
        problem.body.invalidFields = sorted({
            loc[1] for error in exc.errors() if len(loc := error["loc"]) >= 2 and loc[1] in known
        })
        return await problem_response(request, problem)

    @api.get(
        "/health",
        tags=["System"],
        operation_id="getHealth",
        summary="Check API and database readiness",
        description="Bootstrap readiness only. No credentials or database error details are returned.",
        response_model=HealthResponse,
        response_description="API and database are ready",
        responses={503: {"model": HealthUnavailable, "description": "Database unavailable"}},
        openapi_extra={"security": []},
    )
    def health(request: Request):
        try:
            with request.app.state.database_engine.connect() as connection:
                connection.execute(text("SELECT 1")).scalar_one()
                if os.environ.get("CUCKOO_ENV") == "production":
                    if connection.scalar(text("SELECT version_num FROM alembic_version")) != "0012_revisions":
                        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "down"})
        except SQLAlchemyError:
            return JSONResponse(
                status_code=503,
                content=HealthUnavailable(status="unavailable", database="down").model_dump(),
            )
        return HealthResponse(status="ok", database="up")

    api.include_router(identity_router)
    api.include_router(tasks_router)
    api.include_router(applications_router)
    api.include_router(conversation_router)
    api.include_router(evidence_router)
    api.include_router(evidence_review_router)
    generate_openapi = api.openapi

    def documented_openapi():
        schema = generate_openapi()
        schemas = schema["components"]["schemas"]
        schemas["Problem"] = ProblemBody.model_json_schema()
        for path in schema["paths"].values():
            for operation in path.values():
                operation["responses"].pop("422", None)
        schemas.pop("HTTPValidationError", None)
        schemas.pop("ValidationError", None)
        return schema

    api.openapi = documented_openapi

    # The canonical contract's server URL includes /api/v1. Mounting keeps generated
    # operation paths relative to that same base instead of duplicating the prefix.
    application = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @application.middleware("http")
    async def private_api(request: Request, call_next):
        started = monotonic()
        response = await call_next(request)
        if response.status_code >= 500 or monotonic() - started > 2:
            logging.getLogger("uvicorn.error").warning(
                "api method=%s endpoint=%s status=%d elapsed_ms=%d",
                request.method, getattr(request.scope.get("route"), "name", "unknown"),
                response.status_code, int((monotonic() - started) * 1000),
            )
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    application.mount("/api/v1", api)

    return application


app = create_app()

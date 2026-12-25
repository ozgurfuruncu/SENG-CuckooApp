from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class ProblemBody(BaseModel):
    title: str
    status: int
    code: str
    invalidFields: list[str] = Field(default_factory=list)


class Problem(Exception):
    def __init__(self, status: int, code: str, title: str, headers: dict[str, str] | None = None):
        super().__init__(title)
        self.body = ProblemBody(title=title, status=status, code=code)
        self.headers = headers


async def problem_response(_request: Request, problem: Problem) -> JSONResponse:
    return JSONResponse(
        status_code=problem.body.status,
        content=problem.body.model_dump(exclude_defaults=True),
        media_type="application/problem+json",
        headers=problem.headers,
    )


def problem_spec(description: str) -> dict:
    return {
        "description": description,
        "content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}},
    }

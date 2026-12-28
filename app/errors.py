"""One shape for all the errors, the one of RFC 9457 (Problem Details for HTTP APIs)."""

from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException


class InvalidField(BaseModel):
    pointer: str = Field(description="Place of the value in the request", examples=["#/0/hr"])
    detail: str


class Problem(BaseModel):
    title: str = Field(examples=["Unprocessable Content"])
    status: int = Field(examples=[422])
    detail: str = Field(examples=["1 value of the request isn't valid"])
    errors: list[InvalidField] = []


def answer(
    status: int,
    detail: str,
    errors: list[InvalidField] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    problem = Problem(
        title=HTTPStatus(status).phrase, status=status, detail=detail, errors=errors or []
    )
    return JSONResponse(
        problem.model_dump(exclude_defaults=True),
        status,
        headers,
        media_type="application/problem+json",
    )


async def http_error(_: Request, error: HTTPException) -> JSONResponse:
    return answer(error.status_code, error.detail, headers=error.headers)


async def validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
    problems = error.errors()
    if problems[0]["type"] == "json_invalid":
        return answer(422, f"The body isn't valid JSON: {problems[0]['ctx']['error']}")

    # Pydantic says ("body", 0, "hr"), and a JSON pointer says "#/0/hr"
    errors = [
        InvalidField(
            pointer="#" + "".join(f"/{step}" for step in problem["loc"][1:]),
            detail=problem["msg"],
        )
        for problem in problems
    ]
    count = "1 value" if len(errors) == 1 else f"{len(errors)} values"
    verb = "isn't" if len(errors) == 1 else "aren't"
    return answer(422, f"{count} of the request {verb} valid", errors)


async def unexpected_error(_: Request, __: Exception) -> JSONResponse:
    # The client only needs to know that it's our fault. The details stay in the logs
    return answer(500, "Something failed on our side")


def add_error_handlers(app: FastAPI) -> None:
    app.exception_handler(HTTPException)(http_error)
    app.exception_handler(RequestValidationError)(validation_error)
    app.exception_handler(Exception)(unexpected_error)

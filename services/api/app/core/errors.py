"""Uniform error envelope: {"error": {"code", "message", "request_id", "fields"}}."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import DataError, OperationalError
from sqlalchemy.exc import TimeoutError as NoFreeConnection
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("scl.error")


class FieldError(BaseModel):
    field: str
    code: str


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str
    fields: list[FieldError] = []


class ErrorResponse(BaseModel):
    error: ErrorBody


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        headers: dict[str, str] | None = None,
        fields: list[FieldError] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers
        self.fields = fields


def error_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """Document the error envelope in OpenAPI for the given statuses.

    The description is explicit because the default wording changes between Python versions.
    """
    return {status: {"model": ErrorResponse, "description": "Error"} for status in statuses}


def error_response(
    request_id: str,
    status: int,
    code: str,
    message: str,
    *,
    fields: list[FieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(code=code, message=message, request_id=request_id, fields=fields or [])
    )
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


_HTTP_MESSAGES = {
    404: ("NOT_FOUND", "No se ha encontrado el recurso solicitado."),
    405: ("METHOD_NOT_ALLOWED", "Método no permitido."),
    413: ("TOO_LARGE", "Has enviado demasiados datos de una vez."),
}


def _rid(request: Request) -> str:
    return str(getattr(request.state, "request_id", "-"))


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error_response(
            _rid(request),
            exc.status,
            exc.code,
            exc.message,
            fields=exc.fields,
            headers=exc.headers,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code, message = _HTTP_MESSAGES.get(
            exc.status_code, ("HTTP_ERROR", "No se ha podido procesar la solicitud.")
        )
        return error_response(_rid(request), exc.status_code, code, message)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo submitted values: they may contain a password.
        fields = [
            FieldError(field=".".join(str(p) for p in e["loc"][1:]) or "body", code=e["type"])
            for e in exc.errors()
        ]
        return error_response(
            _rid(request), 422, "VALIDATION_ERROR", "Revisa los datos enviados.", fields=fields
        )

    @app.exception_handler(DataError)
    async def _unstorable_value(request: Request, exc: DataError) -> JSONResponse:
        # Valid JSON that PostgreSQL cannot store, such as a null character or a huge number.
        return error_response(_rid(request), 422, "VALIDATION_ERROR", "Revisa los datos enviados.")

    @app.exception_handler(NoFreeConnection)
    @app.exception_handler(OperationalError)
    async def _db_unavailable(request: Request, exc: Exception) -> JSONResponse:
        logger.error("database_unavailable", extra={"request_id": _rid(request)})
        return error_response(
            _rid(request),
            503,
            "DATABASE_UNAVAILABLE",
            "La base de datos no está disponible. Inténtalo de nuevo en unos minutos.",
        )

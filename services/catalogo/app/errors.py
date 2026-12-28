import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.events import EventsUnavailable

VALIDATION_MESSAGES = {
    "missing": "es obligatorio",
    "string_too_short": "no puede estar vacío",
    "greater_than": "debe ser mayor que {gt}",
    "less_than_equal": "no puede ser mayor que {le}",
    "timezone_aware": "debe incluir la zona horaria",
}
HTTP_ERRORS = {
    404: ("RUTA_NO_ENCONTRADA", "La ruta no existe"),
    405: ("METODO_NO_PERMITIDO", "La ruta no admite ese método"),
}


class ErrorDetail(BaseModel):
    codigo: str
    mensaje: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def to_response(status: int, code: str, message: str) -> JSONResponse:
    body = {"error": {"codigo": code, "mensaje": message}}
    return JSONResponse(status_code=status, content=body)


def describe(error: dict) -> str:
    # The location also has positions, for example inside a broken JSON
    field = [part for part in error["loc"] if isinstance(part, str)][-1]
    message = VALIDATION_MESSAGES.get(error["type"], "no es válido")
    return f"{field}: {message.format(**error.get('ctx', {}))}"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, error: ApiError):
        return to_response(error.status, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(
        request: Request, error: RequestValidationError
    ):
        message = "; ".join(describe(item) for item in error.errors())
        return to_response(422, "DATOS_NO_VALIDOS", message)

    @app.exception_handler(HTTPException)
    async def handle_http(request: Request, error: HTTPException):
        code, message = HTTP_ERRORS.get(
            error.status_code, ("ERROR_HTTP", str(error.detail))
        )
        return to_response(error.status_code, code, message)

    @app.exception_handler(psycopg.OperationalError)
    async def handle_database_down(
        request: Request, error: psycopg.OperationalError
    ):
        return to_response(
            503,
            "BD_NO_DISPONIBLE",
            "No se puede conectar con la base de datos",
        )

    @app.exception_handler(EventsUnavailable)
    async def handle_events_down(request: Request, error: EventsUnavailable):
        return to_response(
            503, "EVENTOS_NO_DISPONIBLES", "No se pueden enviar los avisos"
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, error: Exception):
        return to_response(500, "ERROR_INTERNO", "Ha ocurrido un error")

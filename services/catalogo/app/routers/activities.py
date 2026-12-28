from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

from app.errors import ApiError, ErrorResponse
from app.logic.activities import can_create_activities, find_date_problems
from app.repositories.activities import create_activity
from app.repositories.users import get_role

router = APIRouter(prefix="/api/v1/actividades", tags=["Actividades"])

# PostgreSQL can't store the null character
Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, pattern=r"^[^\x00]*$"
    ),
]
# The upper limit is the largest integer PostgreSQL can store
Capacity = Annotated[int, Field(gt=0, le=2_147_483_647)]


class NewActivity(BaseModel):
    titulo: Text
    descripcion: Text
    categoria: Text
    lugar: Text
    inicio: AwareDatetime
    fin: AwareDatetime
    aforo: Capacity
    apertura_inscripcion: AwareDatetime
    cierre_inscripcion: AwareDatetime


class Activity(NewActivity):
    id: UUID
    organizador_id: UUID
    estado: str


async def get_organizer_id(
    request: Request, x_usuario_id: Annotated[str | None, Header()] = None
) -> UUID:
    unidentified = ApiError(
        401,
        "USUARIO_NO_IDENTIFICADO",
        "X-Usuario-Id debe ser el identificador de un usuario",
    )
    try:
        user_id = UUID(x_usuario_id or "")
    except ValueError:
        raise unidentified

    async with request.app.state.pool.connection() as connection:
        role = await get_role(connection, user_id)
    if role is None:
        raise unidentified
    if not can_create_activities(role):
        raise ApiError(
            403, "SIN_PERMISO", "Solo un organizador puede crear actividades"
        )
    return user_id


@router.post(
    "",
    status_code=201,
    summary="Crear una actividad en borrador",
    responses={
        401: {"model": ErrorResponse, "description": "Usuario desconocido"},
        403: {"model": ErrorResponse, "description": "No es organizador"},
        422: {"model": ErrorResponse, "description": "Datos no válidos"},
    },
)
async def create(
    request: Request,
    organizer_id: Annotated[UUID, Depends(get_organizer_id)],
    activity: NewActivity,
) -> Activity:
    problems = find_date_problems(
        start=activity.inicio,
        end=activity.fin,
        registration_opens=activity.apertura_inscripcion,
        registration_closes=activity.cierre_inscripcion,
        now=datetime.now(UTC),
    )
    if problems:
        raise ApiError(422, "DATOS_NO_VALIDOS", "; ".join(problems))

    async with request.app.state.pool.connection() as connection:
        return await create_activity(
            connection, organizer_id, activity.model_dump()
        )

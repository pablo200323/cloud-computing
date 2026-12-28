from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Request
from pydantic import AwareDatetime, BaseModel, Field, StringConstraints

from app.errors import ApiError, ErrorResponse
from app.events import publish
from app.logic.activities import (
    can_be_published,
    can_manage_activities,
    find_date_problems,
)
from app.repositories.activities import (
    create_activity,
    get_published,
    list_published,
    lock_activity,
    mark_as_published,
)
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


class ActivityPublished(BaseModel):
    id: UUID
    organizador_id: UUID
    titulo: str
    aforo: int
    inicio: datetime
    apertura_inscripcion: datetime
    cierre_inscripcion: datetime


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
    if not can_manage_activities(role):
        raise ApiError(
            403, "SIN_PERMISO", "Solo un organizador puede hacer esto"
        )
    return user_id


@router.get("", summary="Listar las actividades publicadas")
async def list_activities(
    request: Request,
    categoria: Text | None = None,
    desde: AwareDatetime | None = None,
    hasta: AwareDatetime | None = None,
) -> list[Activity]:
    async with request.app.state.pool.connection() as connection:
        return await list_published(connection, categoria, desde, hasta)


@router.get(
    "/{id}",
    summary="Consultar una actividad publicada",
    responses={404: {"model": ErrorResponse, "description": "No existe"}},
)
async def get_activity(
    request: Request, activity_id: Annotated[UUID, Path(alias="id")]
) -> Activity:
    async with request.app.state.pool.connection() as connection:
        activity = await get_published(connection, activity_id)
    if activity is None:
        raise ApiError(
            404, "ACTIVIDAD_NO_ENCONTRADA", "La actividad no existe"
        )
    return activity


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


@router.post(
    "/{id}/publicar",
    summary="Publicar una actividad en borrador",
    responses={
        401: {"model": ErrorResponse, "description": "Usuario desconocido"},
        403: {"model": ErrorResponse, "description": "No es su organizador"},
        404: {"model": ErrorResponse, "description": "No existe"},
        409: {"model": ErrorResponse, "description": "No se puede publicar"},
        503: {"model": ErrorResponse, "description": "RabbitMQ no responde"},
    },
)
async def publish_activity(
    request: Request,
    organizer_id: Annotated[UUID, Depends(get_organizer_id)],
    activity_id: Annotated[UUID, Path(alias="id")],
) -> Activity:
    state = request.app.state
    async with state.pool.connection() as connection:
        # Locked, so two requests at once can't both publish it
        activity = await lock_activity(connection, activity_id)
        if activity is None:
            raise ApiError(
                404, "ACTIVIDAD_NO_ENCONTRADA", "La actividad no existe"
            )
        if activity["organizador_id"] != organizer_id:
            raise ApiError(
                403, "SIN_PERMISO", "La actividad es de otro organizador"
            )
        if not can_be_published(
            activity["estado"], activity["inicio"], datetime.now(UTC)
        ):
            raise ApiError(
                409,
                "ACTIVIDAD_NO_PUBLICABLE",
                "Solo se puede publicar un borrador que no haya empezado",
            )

        published = await mark_as_published(connection, activity_id)
        # Before the commit: if RabbitMQ fails, the activity stays a draft
        event = ActivityPublished.model_validate(published)
        await publish(
            state.rabbitmq_url,
            "actividad.publicada",
            event.model_dump_json().encode(),
        )
    return published

import logging
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    Path,
    Request,
)
from pydantic import BaseModel

from app.errors import ApiError, ErrorResponse
from app.events import EventsUnavailable, publish
from app.logic.holds import HOLD_DURATION, find_closed_reason
from app.repositories.holds import save_hold, use_hold
from app.repositories.quotas import (
    count_confirmed,
    get_free_places,
    get_registration_period,
    take_place,
)
from app.repositories.registrations import (
    create_registration,
    is_registered,
)

router = APIRouter(prefix="/api/v1/actividades", tags=["Reservas"])
logger = logging.getLogger(__name__)


class Availability(BaseModel):
    plazas_libres: int


class Hold(BaseModel):
    actividad_id: UUID
    expira_en: datetime
    plazas_restantes: int


class Registration(BaseModel):
    id: UUID
    actividad_id: UUID
    estado: str
    origen: str
    confirmada_en: datetime


class RegistrationConfirmed(BaseModel):
    actividad_id: UUID
    usuario_id: UUID
    titulo: str


def get_user_id(
    x_usuario_id: Annotated[str | None, Header()] = None
) -> UUID:
    # Users live in Catálogo, so here we only check that it is a valid id
    try:
        return UUID(x_usuario_id or "")
    except ValueError:
        raise ApiError(
            401,
            "USUARIO_NO_IDENTIFICADO",
            "X-Usuario-Id debe ser el identificador de un usuario",
        )


@router.get(
    "/{id}/disponibilidad",
    summary="Consultar las plazas libres de una actividad",
    responses={404: {"model": ErrorResponse, "description": "No existe"}},
)
async def get_availability(
    request: Request, activity_id: Annotated[UUID, Path(alias="id")]
) -> Availability:
    async with request.app.state.pool.connection() as connection:
        free_places = await get_free_places(connection, activity_id)
    if free_places is None:
        raise ApiError(
            404, "ACTIVIDAD_NO_ENCONTRADA", "La actividad no existe"
        )
    return Availability(plazas_libres=free_places)


@router.post(
    "/{id}/retenciones",
    status_code=201,
    summary="Reservar una plaza durante 10 minutos",
    responses={
        401: {"model": ErrorResponse, "description": "Falta el usuario"},
        404: {"model": ErrorResponse, "description": "No existe"},
        409: {
            "model": ErrorResponse,
            "description": "Sin plazas, inscripción cerrada o ya tiene plaza",
        },
    },
)
async def hold_place(
    request: Request,
    user_id: Annotated[UUID, Depends(get_user_id)],
    activity_id: Annotated[UUID, Path(alias="id")],
) -> Hold:
    # Any error inside this block undoes the hold and the place
    async with request.app.state.pool.connection() as connection:
        period = await get_registration_period(connection, activity_id)
        if period is None:
            raise ApiError(
                404, "ACTIVIDAD_NO_ENCONTRADA", "La actividad no existe"
            )
        closed_reason = find_closed_reason(*period, now=datetime.now(UTC))
        if closed_reason:
            raise ApiError(409, "INSCRIPCION_CERRADA", closed_reason)

        hold = await save_hold(
            connection, activity_id, user_id, HOLD_DURATION
        )
        if hold is None or await is_registered(
            connection, activity_id, user_id
        ):
            raise ApiError(
                409, "YA_TIENE_PLAZA", "Ya tienes una plaza en esta actividad"
            )
        if hold["renovada"]:
            places_left = await get_free_places(connection, activity_id)
        else:
            places_left = await take_place(connection, activity_id)
        if places_left is None:
            raise ApiError(
                409, "SIN_PLAZAS", "No quedan plazas libres en esta actividad"
            )
    return Hold(
        actividad_id=activity_id,
        expira_en=hold["expira_en"].astimezone(UTC),
        plazas_restantes=places_left,
    )


async def notify_confirmed(
    rabbitmq_url: str, event: RegistrationConfirmed
) -> None:
    try:
        await publish(
            rabbitmq_url,
            "inscripcion.confirmada",
            [event.model_dump_json().encode()],
        )
    except EventsUnavailable as error:
        # The registration is already saved, only the notice is lost
        logger.warning("Confirmation notice not sent: %s", error)


@router.post(
    "/{id}/inscripciones",
    status_code=201,
    summary="Confirmar la plaza reservada",
    responses={
        401: {"model": ErrorResponse, "description": "Falta el usuario"},
        404: {"model": ErrorResponse, "description": "No existe"},
        409: {"model": ErrorResponse, "description": "Ya está inscrito"},
        410: {"model": ErrorResponse, "description": "Reserva caducada"},
    },
)
async def confirm_place(
    request: Request,
    background: BackgroundTasks,
    user_id: Annotated[UUID, Depends(get_user_id)],
    activity_id: Annotated[UUID, Path(alias="id")],
) -> Registration:
    state = request.app.state
    async with state.pool.connection() as connection:
        if not await use_hold(connection, activity_id, user_id):
            if await get_free_places(connection, activity_id) is None:
                raise ApiError(
                    404, "ACTIVIDAD_NO_ENCONTRADA", "La actividad no existe"
                )
            if await is_registered(connection, activity_id, user_id):
                raise ApiError(
                    409, "YA_TIENE_PLAZA", "Ya estás inscrito en la actividad"
                )
            raise ApiError(
                410,
                "RETENCION_CADUCADA",
                "No tienes una plaza reservada o ya ha caducado",
            )
        # The place was already taken when it was put on hold
        title = await count_confirmed(connection, activity_id)
        registration = await create_registration(
            connection, activity_id, user_id
        )

    # It runs after the response, so RabbitMQ can't delay it
    event = RegistrationConfirmed(
        actividad_id=activity_id, usuario_id=user_id, titulo=title
    )
    background.add_task(notify_confirmed, state.rabbitmq_url, event)
    return Registration(
        **registration
        | {"confirmada_en": registration["confirmada_en"].astimezone(UTC)}
    )

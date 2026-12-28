from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Request
from pydantic import BaseModel

from app.errors import ApiError, ErrorResponse
from app.logic.holds import HOLD_DURATION, find_closed_reason
from app.repositories.holds import save_hold
from app.repositories.quotas import (
    get_free_places,
    get_registration_period,
    take_place,
)

router = APIRouter(prefix="/api/v1/actividades", tags=["Reservas"])


class Availability(BaseModel):
    plazas_libres: int


class Hold(BaseModel):
    actividad_id: UUID
    expira_en: datetime
    plazas_restantes: int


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
        if hold is None:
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

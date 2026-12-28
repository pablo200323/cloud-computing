from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Request
from pydantic import BaseModel

from app.errors import ApiError, ErrorResponse
from app.repositories.quotas import get_free_places

router = APIRouter(prefix="/api/v1/actividades", tags=["Reservas"])


class Availability(BaseModel):
    plazas_libres: int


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

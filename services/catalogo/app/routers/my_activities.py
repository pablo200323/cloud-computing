from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.errors import ErrorResponse
from app.identity import get_organizer_id
from app.repositories.activities import list_by_organizer
from app.routers.activities import Activity

router = APIRouter(prefix="/api/v1/mis-actividades", tags=["Actividades"])


@router.get(
    "",
    summary="Listar mis actividades, también los borradores",
    responses={
        401: {"model": ErrorResponse, "description": "Usuario desconocido"},
        403: {"model": ErrorResponse, "description": "No es organizador"},
    },
)
async def list_my_activities(
    request: Request, organizer_id: Annotated[UUID, Depends(get_organizer_id)]
) -> list[Activity]:
    async with request.app.state.pool.connection() as connection:
        return await list_by_organizer(connection, organizer_id)

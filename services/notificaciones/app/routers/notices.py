from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.errors import ErrorResponse
from app.identity import get_user_id
from app.repositories.notices import list_notices

router = APIRouter(prefix="/api/v1/notificaciones", tags=["Avisos"])


class Notice(BaseModel):
    id: UUID
    actividad_id: UUID
    tipo: str
    mensaje: str
    fecha: datetime


@router.get(
    "",
    summary="Consultar mis avisos",
    responses={
        401: {"model": ErrorResponse, "description": "Falta el usuario"}
    },
)
async def list_my_notices(
    request: Request, user_id: Annotated[UUID, Depends(get_user_id)]
) -> list[Notice]:
    async with request.app.state.pool.connection() as connection:
        return await list_notices(connection, user_id)

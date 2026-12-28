from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.errors import ErrorResponse
from app.identity import get_user_id
from app.repositories.holds import list_active
from app.repositories.registrations import list_confirmed

router = APIRouter(prefix="/api/v1/inscripciones", tags=["Inscripciones"])


class MyHold(BaseModel):
    actividad_id: UUID
    titulo: str
    inicio: datetime
    expira_en: datetime


class MyRegistration(BaseModel):
    id: UUID
    actividad_id: UUID
    titulo: str
    inicio: datetime
    estado: str
    confirmada_en: datetime


class MyRegistrations(BaseModel):
    retenciones: list[MyHold]
    inscripciones: list[MyRegistration]


@router.get(
    "",
    summary="Consultar mis reservas e inscripciones",
    responses={
        401: {"model": ErrorResponse, "description": "Falta el usuario"}
    },
)
async def list_my_registrations(
    request: Request, user_id: Annotated[UUID, Depends(get_user_id)]
) -> MyRegistrations:
    async with request.app.state.pool.connection() as connection:
        holds = await list_active(connection, user_id)
        registrations = await list_confirmed(connection, user_id)
    return MyRegistrations(retenciones=holds, inscripciones=registrations)

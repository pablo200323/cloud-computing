from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request
from pydantic import BaseModel

from app.errors import ApiError, ErrorResponse
from app.fields import Text
from app.identity import require_admin
from app.repositories.users import (
    change_role,
    find_by_email,
    get_user,
    list_users,
)

router = APIRouter(prefix="/api/v1", tags=["Usuarios"])


class Login(BaseModel):
    email: Text


class NewRole(BaseModel):
    rol: Literal["PARTICIPANTE", "ORGANIZADOR"]


class User(BaseModel):
    id: UUID
    nombre: str
    email: str
    rol: str


@router.post(
    "/sesiones",
    summary="Iniciar sesión con el email",
    responses={
        401: {"model": ErrorResponse, "description": "Email desconocido"},
        422: {"model": ErrorResponse, "description": "Datos no válidos"},
    },
)
async def log_in(request: Request, login: Login) -> User:
    async with request.app.state.pool.connection() as connection:
        user = await find_by_email(connection, login.email)
    if user is None:
        raise ApiError(
            401,
            "USUARIO_NO_IDENTIFICADO",
            "No hay ningún usuario con ese email",
        )
    return user


@router.get(
    "/usuarios",
    summary="Listar los usuarios",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Usuario desconocido"},
        403: {"model": ErrorResponse, "description": "No es administrador"},
    },
)
async def list_all(request: Request) -> list[User]:
    async with request.app.state.pool.connection() as connection:
        return await list_users(connection)


@router.patch(
    "/usuarios/{id}/rol",
    summary="Dar o quitar el rol de organizador",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Usuario desconocido"},
        403: {"model": ErrorResponse, "description": "No es administrador"},
        404: {"model": ErrorResponse, "description": "No existe"},
        409: {"model": ErrorResponse, "description": "Es administrador"},
        422: {"model": ErrorResponse, "description": "Datos no válidos"},
    },
)
async def update_role(
    request: Request,
    user_id: Annotated[UUID, Path(alias="id")],
    new_role: NewRole,
) -> User:
    async with request.app.state.pool.connection() as connection:
        user = await change_role(connection, user_id, new_role.rol)
        if user is not None:
            return user
        if await get_user(connection, user_id) is None:
            raise ApiError(
                404, "USUARIO_NO_ENCONTRADO", "El usuario no existe"
            )
        raise ApiError(
            409,
            "ROL_NO_MODIFICABLE",
            "No se puede cambiar el rol de un administrador",
        )

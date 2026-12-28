from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request

from app.errors import ApiError
from app.logic.activities import can_manage_activities
from app.logic.users import can_manage_users
from app.repositories.users import get_user


async def get_current_user(
    request: Request, x_usuario_id: Annotated[str | None, Header()] = None
) -> dict:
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
        user = await get_user(connection, user_id)
    if user is None:
        raise unidentified
    return user


def get_organizer_id(
    user: Annotated[dict, Depends(get_current_user)],
) -> UUID:
    if not can_manage_activities(user["rol"]):
        raise ApiError(
            403, "SIN_PERMISO", "Solo un organizador puede hacer esto"
        )
    return user["id"]


def require_admin(user: Annotated[dict, Depends(get_current_user)]) -> None:
    if not can_manage_users(user["rol"]):
        raise ApiError(
            403, "SIN_PERMISO", "Solo un administrador puede hacer esto"
        )

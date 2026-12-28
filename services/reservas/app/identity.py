from typing import Annotated
from uuid import UUID

from fastapi import Header

from app.errors import ApiError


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

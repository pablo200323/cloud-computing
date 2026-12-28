import logging

import psycopg
from fastapi import APIRouter, Request

from app.database import check_database
from app.errors import ApiError
from app.events import check_rabbitmq

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health(request: Request):
    try:
        await check_database(request.app.state.pool)
    except (psycopg.Error, TimeoutError) as error:
        logger.warning("Database check failed: %r", error)
        raise ApiError(
            503,
            "BD_NO_DISPONIBLE",
            "No se puede conectar con la base de datos",
        )
    await check_rabbitmq(request.app.state.rabbitmq_url)
    return {"estado": "ok"}

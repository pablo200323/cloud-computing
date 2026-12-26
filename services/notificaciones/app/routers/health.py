import logging

import psycopg
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.database import check_database

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health(request: Request):
    try:
        await check_database(request.app.state.pool)
    except (psycopg.Error, TimeoutError) as error:
        logger.warning("Database check failed: %r", error)
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "codigo": "BD_NO_DISPONIBLE",
                    "mensaje": "No se puede conectar con la base de datos",
                }
            },
        )
    return {"estado": "ok"}

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Settings
from app.database import create_pool
from app.routers import health

settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = create_pool(settings.database_url)
    # Don't wait for the database, so the service can start before it
    await app.state.pool.open(wait=False)
    yield
    await app.state.pool.close()


app = FastAPI(title="Notificaciones", lifespan=lifespan)
app.include_router(health.router)

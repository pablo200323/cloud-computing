from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Settings
from app.database import create_pool
from app.errors import register_error_handlers
from app.routers import activities, health, my_activities, users

settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.rabbitmq_url = settings.rabbitmq_url
    app.state.pool = create_pool(settings.database_url)
    # Don't wait for the database, so the service can start before it
    await app.state.pool.open(wait=False)
    yield
    await app.state.pool.close()


app = FastAPI(
    title="Catálogo",
    lifespan=lifespan,
    docs_url="/api/v1/catalogo/docs",
    openapi_url="/api/v1/catalogo/openapi.json",
    redoc_url=None,
)
register_error_handlers(app)
app.include_router(health.router)
app.include_router(activities.router)
app.include_router(my_activities.router)
app.include_router(users.router)

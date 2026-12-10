from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app.api.v1.router import router as api_router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging()
logger = structlog.get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting application lifespan",
                service=settings.app_name,
                version=settings.app_version,
                environment=settings.environment)

    try:
        yield
    finally:
        logger.info("Ending application lifespan",
                    service=settings.app_name,
                    version=settings.app_version,
                    environment=settings.environment)
def create_app() -> FastAPI:

    application  = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        debug = settings.debug
    )

    application.include_router(api_router, prefix=settings.api_v1_prefix)
    return application

app = create_app()



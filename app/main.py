from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app.api.v1.router import router as api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.runtime import create_agent_runtime
from app.domain.leads.rules import QualificationRules
from app.services.chat import ChatService

settings = get_settings()
configure_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:

    logger.info(
        "Starting application lifespan",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )

    graph = create_agent_runtime()

    rules = QualificationRules(
        minimum_budget=settings.minimum_budget,
        currency=settings.business_currency,
        supported_locations=settings.supported_locations,
        maximum_timeline_days=settings.maximum_timeline_days,
    )
    chat_service = ChatService(
        graph=graph,
        rules=rules,
        business_id=settings.business_id,
    )

    app.state.agent_graph = graph
    app.state.chat_service = chat_service

    logger.info(
        "Agent runtime initialized",
        graph_id=id(graph),
        checkpointer_id=id(graph.checkpointer),
        chat_service_id=id(chat_service),
        business_id=str(settings.business_id),
    )

    try:
        yield

    finally:
        del app.state.chat_service
        del app.state.agent_graph

        logger.info(
            "Ending application lifespan",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
        )


def create_app() -> FastAPI:

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        debug=settings.debug,
    )

    application.include_router(
        api_router,
        prefix=settings.api_v1_prefix,
    )

    return application


app = create_app()

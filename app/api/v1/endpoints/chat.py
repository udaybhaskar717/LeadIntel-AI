from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_chat_service
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat import ChatService
from app.services.exceptions import (
    ChatProcessingError,
    ConversationNotFoundError,
)

router = APIRouter()

logger = structlog.get_logger(__name__)


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Process a customer message",
    responses={
        404: {
            "description": "Conversation not found",
        },
        502: {
            "description": "Message processing failed",
        },
    },
)
def chat(
    request: ChatRequest,
    service: Annotated[
        ChatService,
        Depends(get_chat_service),
    ],
) -> ChatResponse:

    try:
        return service.chat(request)

    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        ) from exc

    except ChatProcessingError as exc:
        logger.warning(
            "chat_processing_failed",
            error_type=type(exc).__name__,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Customer message processing failed",
        ) from exc

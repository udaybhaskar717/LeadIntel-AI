from langchain_openai import ChatOpenAI

from app.core.config import get_settings


def create_chat_model() -> ChatOpenAI:

    settings = get_settings()

    if settings.openai_api_key is None:
        raise ValueError("OpenAI API key is not configured")

    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0,
        timeout=30,
        max_retries=2,
    )

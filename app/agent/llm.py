from langchain_groq import ChatGroq

from app.config import Settings


def create_llm(settings: Settings) -> ChatGroq:
    return ChatGroq(
        api_key=settings.api_key,
        model=settings.model,
        temperature=0,
        timeout=settings.timeout,
        max_retries=settings.retries,
    )

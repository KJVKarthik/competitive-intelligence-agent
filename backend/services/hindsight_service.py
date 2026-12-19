
from hindsight_client import Hindsight

from backend.config.settings import get_settings


def get_hindsight_client():
    settings = get_settings()

    if not settings.hindsight_api_key:
        raise RuntimeError("Hindsight API key is missing")

    if not settings.hindsight_bank_id:
        raise RuntimeError("Hindsight bank ID is missing")

    return Hindsight(
        base_url=settings.hindsight_base_url,
        api_key=settings.hindsight_api_key,
        timeout=30.0,
    )


def store_memory(content: str, context: str = "Competitive intelligence"):
    client = get_hindsight_client()
    settings = get_settings()

    try:
        return client.retain(
            bank_id=settings.hindsight_bank_id,
            content=content,
            context=context,
            metadata={"source": "MarketIntel AI"},
        )
    finally:
        client.close()


def search_memory(query: str):
    client = get_hindsight_client()
    settings = get_settings()

    try:
        result = client.recall(
            bank_id=settings.hindsight_bank_id,
            query=query,
            budget="low",
        )

        return [
            {
                "text": memory.text,
                "type": memory.type,
            }
            for memory in result.results
        ]
    finally:
        client.close()


def reflect_memory(query: str, context: str = ""):
    client = get_hindsight_client()
    settings = get_settings()

    try:
        result = client.reflect(
            bank_id=settings.hindsight_bank_id,
            query=query,
            context=context,
            budget="low",
        )
        return result.text
    finally:
        client.close()


def close_hindsight_client():
    # Clients are now closed immediately after each operation.
    pass

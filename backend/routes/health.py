from datetime import UTC, datetime

from fastapi import APIRouter

router = APIRouter(tags=["System"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "MarketIntel AI API", "timestamp": datetime.now(UTC).isoformat()}

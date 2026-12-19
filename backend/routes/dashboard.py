from fastapi import APIRouter

from backend.schemas.dashboard import DashboardResponse
from backend.services.dashboard_service import get_dashboard

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardResponse)
def dashboard() -> DashboardResponse:
    return get_dashboard()

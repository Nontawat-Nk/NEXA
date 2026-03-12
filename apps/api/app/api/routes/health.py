from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.system import HealthResponse
from app.services.status_service import build_health_response


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def healthcheck() -> HealthResponse:
    return build_health_response(get_settings())

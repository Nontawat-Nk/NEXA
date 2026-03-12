from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.system import StatusResponse
from app.services.status_service import build_status_response


router = APIRouter()


@router.get("/status", response_model=StatusResponse)
def status() -> StatusResponse:
    return build_status_response(get_settings())

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings
from app.database import check_database

router = APIRouter(prefix="/api", tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: str
    database: str


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    db_ok = check_database()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.app_name,
        timestamp=datetime.now(timezone.utc).isoformat(),
        database="connected" if db_ok else "unavailable",
    )

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.adapters.openf1.exceptions import OpenF1UpstreamError
from app.dependencies import get_openf1_service
from app.domain.openf1.query import OpenF1Query
from app.schemas.sessions import SessionListResponse, SessionSummary
from app.services.openf1_service import OpenF1Service

router = APIRouter(prefix="/api", tags=["sessions"])


def _parse_iso_datetime(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _is_historical(row: dict[str, Any], *, now: datetime) -> bool:
    """Session has fully ended (excludes in-progress and future)."""
    return _parse_iso_datetime(str(row["date_end"])) < now


def _to_summary(row: dict[str, Any]) -> SessionSummary:
    return SessionSummary(
        session_key=int(row["session_key"]),
        meeting_key=int(row["meeting_key"]),
        session_name=str(row.get("session_name", "")),
        session_type=str(row.get("session_type", "")),
        circuit_short_name=str(row.get("circuit_short_name", "")),
        country_name=str(row.get("country_name", "")),
        location=str(row.get("location", "")),
        year=int(row.get("year", 0)),
        date_start=str(row["date_start"]),
        date_end=str(row["date_end"]),
        is_cancelled=bool(row.get("is_cancelled", False)),
    )


@router.get("/sessions", response_model=SessionListResponse)
def list_sessions(
    year: int | None = Query(default=None, description="Filter by season year"),
    country_name: str | None = None,
    session_type: str | None = None,
    meeting_key: int | None = None,
    service: OpenF1Service = Depends(get_openf1_service),
) -> SessionListResponse:
    """List completed F1 sessions with start/end times (historical OpenF1 data only)."""
    now = datetime.now(timezone.utc)
    filters: dict[str, Any] = {"date_end<": now.isoformat()}
    if year is not None:
        filters["year"] = year
    if country_name is not None:
        filters["country_name"] = country_name
    if session_type is not None:
        filters["session_type"] = session_type
    if meeting_key is not None:
        filters["meeting_key"] = meeting_key

    query = OpenF1Query(**filters) if filters else None

    try:
        raw = service.get_sessions(query)
    except OpenF1UpstreamError as exc:
        status = exc.status_code or 502
        raise HTTPException(status_code=status, detail=str(exc)) from exc

    historical = [row for row in raw if _is_historical(row, now=now)]
    sessions = [_to_summary(row) for row in historical]
    sessions.sort(key=lambda item: item.date_start, reverse=True)

    return SessionListResponse(count=len(sessions), sessions=sessions)

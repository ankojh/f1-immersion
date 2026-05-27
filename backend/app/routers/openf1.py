from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.adapters.openf1.exceptions import OpenF1UpstreamError
from app.dependencies import get_openf1_service
from app.domain.openf1.catalog import OPENF1_ENDPOINT_CATALOG
from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.query import OpenF1Query
from app.services.openf1_service import OpenF1Service

router = APIRouter(prefix="/api/openf1", tags=["openf1"])

_RESERVED_QUERY_KEYS = frozenset(
    {
        "session_key",
        "meeting_key",
        "driver_number",
        "lap_number",
        "date",
        "date>=",
        "date>",
        "date<=",
        "date<",
        "csv",
        "since",
    }
)


def _build_query(
    request: Request,
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    lap_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> OpenF1Query:
    extra = {
        key: value
        for key, value in request.query_params.multi_items()
        if key not in _RESERVED_QUERY_KEYS
    }
    query = OpenF1Query(
        session_key=session_key,
        meeting_key=meeting_key,
        driver_number=driver_number,
        lap_number=lap_number,
        date_gt=date or date_gt,
        date_gte=date_gte,
        date_lt=date_lt,
        date_lte=date_lte,
        csv=csv,
        **extra,
    )
    if since is not None:
        return query.with_since(since)
    return query


def _handle_upstream(exc: OpenF1UpstreamError) -> HTTPException:
    status = exc.status_code or 502
    return HTTPException(
        status_code=status,
        detail={
            "message": str(exc),
            "upstream_status": exc.status_code,
            "upstream_url": exc.upstream_url,
            "upstream_body": exc.response_body,
        },
    )


def _fetch(
    service: OpenF1Service,
    resource: OpenF1Resource,
    query: OpenF1Query,
    empty_on_statuses: set[int] | None = None,
) -> list[dict[str, Any]]:
    try:
        return service.fetch(resource, query)
    except OpenF1UpstreamError as exc:
        if empty_on_statuses and exc.status_code in empty_on_statuses:
            return []
        raise _handle_upstream(exc) from exc


@router.get("/catalog")
def openf1_catalog(service: OpenF1Service = Depends(get_openf1_service)) -> dict[str, Any]:
    """Which OpenF1 resources are telemetry (poll) vs snapshot (fetch once)."""
    return {
        "upstream": "https://api.openf1.org/v1/",
        "data_mode": "historical",
        "note": "This app targets free historical data (2023+). Live requires a paid OpenF1 subscription.",
        "by_kind": service.catalog_by_kind(),
        "endpoints": [
            {
                "resource": meta.resource.value,
                "path": meta.resource.path,
                "kind": meta.kind.value,
                "sample_rate": meta.sample_rate,
                "description": meta.description,
                "polling_hint": meta.polling_hint,
            }
            for meta in OPENF1_ENDPOINT_CATALOG.values()
        ],
    }


@router.get("/sessions/{session_key}/locations")
def historical_session_locations(
    session_key: int,
    offset_seconds: float = Query(default=0, ge=0),
    window_seconds: float = Query(default=1, gt=0, le=10),
    chunk_minutes: int = Query(default=10, ge=1, le=120),
    per_driver: bool = False,
    service: OpenF1Service = Depends(get_openf1_service),
) -> dict[str, Any]:
    """
    Historical car coordinates for an entire session, grouped by driver.

    Fans out chunked calls to OpenF1 /v1/location between the session's date_start and date_end.
    """
    try:
        return service.get_historical_session_locations(
            session_key,
            offset_seconds=offset_seconds,
            window_seconds=window_seconds,
            chunk_minutes=chunk_minutes,
            per_driver=per_driver,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenF1UpstreamError as exc:
        raise _handle_upstream(exc) from exc


@router.get("/sessions/{session_key}/location-cache")
def cached_session_locations(
    session_key: int,
    offset_seconds: float = Query(default=0, ge=0),
    chunk_minutes: int = Query(default=1, ge=1, le=10),
    max_chunks: int = Query(default=1, ge=1, le=4),
    service: OpenF1Service = Depends(get_openf1_service),
) -> dict[str, Any]:
    """
    Progressively load and cache OpenF1 /v1/location chunks in memory.

    Fetches the chunk containing `offset_seconds` when missing, plus a limited
    number of following chunks. Subsequent requests reuse cached chunks.
    """
    try:
        return service.get_cached_session_locations(
            session_key,
            offset_seconds=offset_seconds,
            chunk_minutes=chunk_minutes,
            max_chunks=max_chunks,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenF1UpstreamError as exc:
        raise _handle_upstream(exc) from exc


@router.get("/car-data")
def car_data(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.CAR_DATA,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/drivers")
def drivers(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.DRIVERS,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/intervals")
def intervals(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.INTERVALS,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/laps")
def laps(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    lap_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.LAPS,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            lap_number,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/location")
def location(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.LOCATION,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
        empty_on_statuses={500, 502, 503, 504},
    )


@router.get("/position")
def position(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.POSITION,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/race-control")
def race_control(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.RACE_CONTROL,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/sessions")
def sessions(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.SESSIONS,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/session-result")
def session_result(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.SESSION_RESULT,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )


@router.get("/starting-grid")
def starting_grid(
    request: Request,
    service: OpenF1Service = Depends(get_openf1_service),
    session_key: int | str | None = None,
    meeting_key: int | str | None = None,
    driver_number: int | None = None,
    date: datetime | None = None,
    date_gte: datetime | None = Query(default=None, alias="date>="),
    date_gt: datetime | None = Query(default=None, alias="date>"),
    date_lte: datetime | None = Query(default=None, alias="date<="),
    date_lt: datetime | None = Query(default=None, alias="date<"),
    since: datetime | None = None,
    csv: bool | None = None,
) -> list[dict[str, Any]]:
    return _fetch(
        service,
        OpenF1Resource.STARTING_GRID,
        _build_query(
            request,
            session_key,
            meeting_key,
            driver_number,
            None,
            date,
            date_gte,
            date_gt,
            date_lte,
            date_lt,
            since,
            csv,
        ),
    )

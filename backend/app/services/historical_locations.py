from __future__ import annotations

from datetime import datetime, timedelta, timezone
from time import sleep
from typing import Any

from app.adapters.openf1.exceptions import OpenF1UpstreamError
from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.query import OpenF1Query
from app.ports.openf1_client import OpenF1ClientPort


_session_cache: dict[int, dict[str, Any]] = {}
_driver_cache: dict[int, list[dict[str, Any]]] = {}
_location_cache: dict[int, dict[str, Any]] = {}


def _parse_openf1_datetime(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _iter_time_chunks(
    start: datetime,
    end: datetime,
    chunk_minutes: int,
) -> list[tuple[datetime, datetime]]:
    if chunk_minutes < 1:
        raise ValueError("chunk_minutes must be at least 1")
    chunks: list[tuple[datetime, datetime]] = []
    cursor = start
    step = timedelta(minutes=chunk_minutes)
    while cursor < end:
        chunk_end = min(cursor + step, end)
        chunks.append((cursor, chunk_end))
        cursor = chunk_end
    return chunks


def _fetch_location_chunk(
    client: OpenF1ClientPort,
    *,
    session_key: int,
    chunk_start: datetime,
    chunk_end: datetime,
    driver_number: int | None = None,
    min_chunk_seconds: int = 30,
    retry_count: int = 0,
) -> list[dict[str, Any]]:
    query = OpenF1Query(
        session_key=session_key,
        driver_number=driver_number,
        date_gt=chunk_start,
        date_lt=chunk_end,
    )
    try:
        return client.fetch(OpenF1Resource.LOCATION, query)
    except OpenF1UpstreamError as exc:
        if exc.status_code == 404:
            return []
        if exc.status_code == 429:
            if retry_count >= 3:
                return []
            sleep(2**retry_count)
            return _fetch_location_chunk(
                client,
                session_key=session_key,
                driver_number=driver_number,
                chunk_start=chunk_start,
                chunk_end=chunk_end,
                min_chunk_seconds=min_chunk_seconds,
                retry_count=retry_count + 1,
            )
        if exc.status_code in {422, 500, 502, 503, 504}:
            window_seconds = (chunk_end - chunk_start).total_seconds()
            if window_seconds <= min_chunk_seconds:
                return []
            midpoint = chunk_start + ((chunk_end - chunk_start) / 2)
            return [
                *_fetch_location_chunk(
                    client,
                    session_key=session_key,
                    driver_number=driver_number,
                    chunk_start=chunk_start,
                    chunk_end=midpoint,
                    min_chunk_seconds=min_chunk_seconds,
                ),
                *_fetch_location_chunk(
                    client,
                    session_key=session_key,
                    driver_number=driver_number,
                    chunk_start=midpoint,
                    chunk_end=chunk_end,
                    min_chunk_seconds=min_chunk_seconds,
                ),
            ]
        raise


def _get_session(client: OpenF1ClientPort, session_key: int) -> dict[str, Any]:
    cached = _session_cache.get(session_key)
    if cached is not None:
        return cached

    sessions = client.fetch(
        OpenF1Resource.SESSIONS,
        OpenF1Query(session_key=session_key),
    )
    if not sessions:
        raise LookupError(f"No session found for session_key={session_key}")

    session = sessions[0]
    _session_cache[session_key] = session
    return session


def _get_drivers(client: OpenF1ClientPort, session_key: int) -> list[dict[str, Any]]:
    cached = _driver_cache.get(session_key)
    if cached is not None:
        return cached

    drivers = client.fetch(
        OpenF1Resource.DRIVERS,
        OpenF1Query(session_key=session_key),
    )
    _driver_cache[session_key] = drivers
    return drivers


def _driver_colors(client: OpenF1ClientPort, session_key: int) -> dict[str, str]:
    colors: dict[str, str] = {}
    for driver in _get_drivers(client, session_key):
        number = driver.get("driver_number")
        color = driver.get("team_colour")
        if number is not None and color:
            colors[str(int(number))] = f"#{str(color).lstrip('#')}"
    return colors


def _build_track_path(points_by_driver: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    if not points_by_driver:
        return []

    driver_rows = max(points_by_driver.values(), key=len)
    path: list[dict[str, Any]] = []
    last_x: float | None = None
    last_y: float | None = None
    min_step = 20

    for row in driver_rows:
        x = row.get("x")
        y = row.get("y")
        z = row.get("z")
        if x is None or y is None or z is None:
            continue
        if last_x is not None and last_y is not None:
            distance = ((float(x) - last_x) ** 2 + (float(y) - last_y) ** 2) ** 0.5
            if distance < min_step:
                continue
        path.append({"x": x, "y": y, "z": z, "date": row.get("date")})
        last_x = float(x)
        last_y = float(y)

    return path


def _group_points_by_driver(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    points_by_driver: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        number = row.get("driver_number")
        if number is not None:
            key = str(int(number))
            points_by_driver.setdefault(key, []).append(row)

    for driver_rows in points_by_driver.values():
        driver_rows.sort(key=lambda row: row.get("date", ""))

    return points_by_driver


def _get_location_cache_entry(
    client: OpenF1ClientPort,
    session_key: int,
    chunk_minutes: int,
) -> dict[str, Any]:
    session = _get_session(client, session_key)
    date_start = _parse_openf1_datetime(session["date_start"])
    date_end = _parse_openf1_datetime(session["date_end"])
    chunks = _iter_time_chunks(date_start, date_end, chunk_minutes)

    cached = _location_cache.get(session_key)
    if cached is not None and cached.get("chunk_minutes") == chunk_minutes:
        return cached

    entry = {
        "session": session,
        "date_start": date_start,
        "date_end": date_end,
        "chunk_minutes": chunk_minutes,
        "chunks": chunks,
        "loaded_chunks": set(),
        "rows": [],
    }
    _location_cache[session_key] = entry
    return entry


def fetch_cached_session_locations(
    client: OpenF1ClientPort,
    session_key: int,
    *,
    offset_seconds: float = 0,
    chunk_minutes: int = 1,
    max_chunks: int = 1,
) -> dict[str, Any]:
    """
    Progressive in-memory loader for historical location data.

    Loads only the chunk containing `offset_seconds`. `max_chunks` is retained
    for API compatibility but is intentionally ignored. Cached chunks are reused
    for later slider moves.
    """
    _ = max_chunks
    entry = _get_location_cache_entry(client, session_key, chunk_minutes)
    chunks: list[tuple[datetime, datetime]] = entry["chunks"]
    loaded_chunks: set[int] = entry["loaded_chunks"]
    rows: list[dict[str, Any]] = entry["rows"]
    date_start: datetime = entry["date_start"]
    date_end: datetime = entry["date_end"]

    target_time = min(date_end, date_start + timedelta(seconds=max(0, offset_seconds)))
    target_chunk_index = 0
    for index, (chunk_start, chunk_end) in enumerate(chunks):
        if chunk_start <= target_time < chunk_end:
            target_chunk_index = index
            break

    loaded_this_call: list[int] = []

    if target_chunk_index not in loaded_chunks and target_chunk_index < len(chunks):
        chunk_start, chunk_end = chunks[target_chunk_index]
        chunk_rows = _fetch_location_chunk(
            client,
            session_key=session_key,
            chunk_start=chunk_start,
            chunk_end=chunk_end,
        )
        rows.extend(chunk_rows)
        loaded_chunks.add(target_chunk_index)
        loaded_this_call.append(target_chunk_index)

    rows.sort(key=lambda row: row.get("date", ""))
    points_by_driver = _group_points_by_driver(rows)
    track_path = _build_track_path(points_by_driver)
    driver_numbers = sorted(int(number) for number in points_by_driver)
    next_missing_chunk = next(
        (index for index in range(len(chunks)) if index not in loaded_chunks),
        None,
    )

    return {
        "mode": "cached",
        "session_key": session_key,
        "session": entry["session"],
        "date_start": date_start.isoformat(),
        "date_end": date_end.isoformat(),
        "session_date_start": date_start.isoformat(),
        "session_date_end": date_end.isoformat(),
        "offset_seconds": offset_seconds,
        "window_seconds": chunk_minutes * 60,
        "chunk_minutes": chunk_minutes,
        "chunk_count": len(chunks),
        "loaded_chunk_count": len(loaded_chunks),
        "loaded_chunks": sorted(loaded_chunks),
        "loaded_this_call": loaded_this_call,
        "next_missing_chunk": next_missing_chunk,
        "is_complete": len(loaded_chunks) == len(chunks),
        "driver_count": len(driver_numbers),
        "driver_numbers": driver_numbers,
        "driver_colors": _driver_colors(client, session_key),
        "track_path": track_path,
        "start_finish": track_path[0] if track_path else None,
        "total_points": len(rows),
        "points_by_driver": points_by_driver,
    }


def fetch_historical_session_locations(
    client: OpenF1ClientPort,
    session_key: int,
    *,
    offset_seconds: float = 0,
    window_seconds: float = 1,
    chunk_minutes: int = 10,
    per_driver: bool = False,
) -> dict[str, Any]:
    """
    Load all historical car coordinates (x, y, z) for a session.

    OpenF1 has no bulk export; this fans out chunked /v1/location calls over the
    session window from /v1/sessions. Historical data only (2023+, no auth).
    """
    session = _get_session(client, session_key)
    date_start = _parse_openf1_datetime(session["date_start"])
    session_date_end = _parse_openf1_datetime(session["date_end"])
    snapshot_start = min(
        session_date_end,
        date_start + timedelta(seconds=max(0, offset_seconds)),
    )
    snapshot_end = min(
        session_date_end,
        snapshot_start + timedelta(seconds=max(0.1, window_seconds)),
    )

    location_rows = _fetch_location_chunk(
        client,
        session_key=session_key,
        chunk_start=snapshot_start,
        chunk_end=snapshot_end,
    )
    driver_numbers = sorted(
        {int(row["driver_number"]) for row in location_rows if row.get("driver_number") is not None}
    )
    points_by_driver = _group_points_by_driver(location_rows)

    return {
        "mode": "historical",
        "session_key": session_key,
        "session": session,
        "date_start": snapshot_start.isoformat(),
        "date_end": snapshot_end.isoformat(),
        "session_date_start": date_start.isoformat(),
        "session_date_end": session_date_end.isoformat(),
        "offset_seconds": offset_seconds,
        "window_seconds": window_seconds,
        "chunk_minutes": chunk_minutes,
        "chunk_count": 1,
        "driver_count": len(driver_numbers),
        "driver_numbers": driver_numbers,
        "total_points": len(location_rows),
        "points_by_driver": points_by_driver,
    }

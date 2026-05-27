from datetime import datetime
from typing import Any

from app.domain.openf1.catalog import OPENF1_ENDPOINT_CATALOG, OpenF1EndpointMeta
from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.kinds import EndpointKind
from app.domain.openf1.query import OpenF1Query
from app.ports.openf1_client import OpenF1ClientPort
from app.services.historical_locations import fetch_historical_session_locations
from app.services.historical_locations import fetch_cached_session_locations


class OpenF1Service:
    """Application service: domain-facing API over the OpenF1 outbound port."""

    def __init__(self, client: OpenF1ClientPort) -> None:
        self._client = client

    def catalog(self) -> list[OpenF1EndpointMeta]:
        return list(OPENF1_ENDPOINT_CATALOG.values())

    def catalog_by_kind(self) -> dict[str, list[str]]:
        grouped: dict[str, list[str]] = {kind.value: [] for kind in EndpointKind}
        for meta in OPENF1_ENDPOINT_CATALOG.values():
            grouped[meta.kind.value].append(meta.resource.value)
        return grouped

    def fetch(
        self,
        resource: OpenF1Resource,
        query: OpenF1Query | None = None,
    ) -> list[dict[str, Any]]:
        return self._client.fetch(resource, query)

    def poll_since(
        self,
        resource: OpenF1Resource,
        since: datetime,
        query: OpenF1Query | None = None,
    ) -> list[dict[str, Any]]:
        """Incremental fetch for telemetry/streaming resources using OpenF1 `date>` filters."""
        base = query or OpenF1Query()
        return self._client.fetch(resource, base.with_since(since))

    # Typed convenience accessors
    def get_car_data(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.CAR_DATA, query)

    def get_drivers(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.DRIVERS, query)

    def get_intervals(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.INTERVALS, query)

    def get_laps(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.LAPS, query)

    def get_location(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.LOCATION, query)

    def get_position(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.POSITION, query)

    def get_race_control(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.RACE_CONTROL, query)

    def get_sessions(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.SESSIONS, query)

    def get_session_result(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.SESSION_RESULT, query)

    def get_starting_grid(self, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        return self.fetch(OpenF1Resource.STARTING_GRID, query)

    def get_historical_session_locations(
        self,
        session_key: int,
        *,
        offset_seconds: float = 0,
        window_seconds: float = 1,
        chunk_minutes: int = 10,
        per_driver: bool = False,
    ) -> dict[str, Any]:
        """All car x/y/z points for a completed session (chunked historical fetch)."""
        return fetch_historical_session_locations(
            self._client,
            session_key,
            offset_seconds=offset_seconds,
            window_seconds=window_seconds,
            chunk_minutes=chunk_minutes,
            per_driver=per_driver,
        )

    def get_cached_session_locations(
        self,
        session_key: int,
        *,
        offset_seconds: float = 0,
        chunk_minutes: int = 1,
        max_chunks: int = 1,
    ) -> dict[str, Any]:
        """Progressively cached car x/y/z points for a completed session."""
        return fetch_cached_session_locations(
            self._client,
            session_key,
            offset_seconds=offset_seconds,
            chunk_minutes=chunk_minutes,
            max_chunks=max_chunks,
        )

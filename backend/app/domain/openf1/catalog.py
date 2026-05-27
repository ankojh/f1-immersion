from __future__ import annotations

from dataclasses import dataclass

from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.kinds import EndpointKind


@dataclass(frozen=True)
class OpenF1EndpointMeta:
    resource: OpenF1Resource
    kind: EndpointKind
    sample_rate: str | None
    description: str
    polling_hint: str


OPENF1_ENDPOINT_CATALOG: dict[OpenF1Resource, OpenF1EndpointMeta] = {
    OpenF1Resource.CAR_DATA: OpenF1EndpointMeta(
        resource=OpenF1Resource.CAR_DATA,
        kind=EndpointKind.TELEMETRY,
        sample_rate="~3.7 Hz",
        description="Per-car telemetry: speed, throttle, brake, gear, RPM, DRS.",
        polling_hint="Poll with session_key, driver_number, and date> last seen.",
    ),
    OpenF1Resource.LOCATION: OpenF1EndpointMeta(
        resource=OpenF1Resource.LOCATION,
        kind=EndpointKind.TELEMETRY,
        sample_rate="~3.7 Hz",
        description="Approximate car position on track (x, y, z).",
        polling_hint="Historical: session_key + date>=/date<= over session window (chunk time ranges).",
    ),
    OpenF1Resource.INTERVALS: OpenF1EndpointMeta(
        resource=OpenF1Resource.INTERVALS,
        kind=EndpointKind.STREAMING,
        sample_rate="~4 s (races only)",
        description="Gap to leader and interval to car ahead.",
        polling_hint="Poll during races with date> cursor; not available outside races.",
    ),
    OpenF1Resource.POSITION: OpenF1EndpointMeta(
        resource=OpenF1Resource.POSITION,
        kind=EndpointKind.STREAMING,
        sample_rate="on change",
        description="Driver position updates throughout a session.",
        polling_hint="Poll with date> to receive position changes only.",
    ),
    OpenF1Resource.RACE_CONTROL: OpenF1EndpointMeta(
        resource=OpenF1Resource.RACE_CONTROL,
        kind=EndpointKind.STREAMING,
        sample_rate="on event",
        description="Flags, safety car, session status, and race control messages.",
        polling_hint="Poll with date> for new messages since last fetch.",
    ),
    OpenF1Resource.DRIVERS: OpenF1EndpointMeta(
        resource=OpenF1Resource.DRIVERS,
        kind=EndpointKind.SNAPSHOT,
        sample_rate=None,
        description="Driver and team metadata for a session.",
        polling_hint="Fetch once per session_key (or when session changes).",
    ),
    OpenF1Resource.SESSIONS: OpenF1EndpointMeta(
        resource=OpenF1Resource.SESSIONS,
        kind=EndpointKind.SNAPSHOT,
        sample_rate="daily (midnight UTC)",
        description="Session schedule and metadata (practice, quali, race, …).",
        polling_hint="Fetch to discover session_key; refresh daily or before events.",
    ),
    OpenF1Resource.SESSION_RESULT: OpenF1EndpointMeta(
        resource=OpenF1Resource.SESSION_RESULT,
        kind=EndpointKind.SNAPSHOT,
        sample_rate=None,
        description="Final standings after a session completes.",
        polling_hint="Fetch after session end; data appears minutes after official results.",
    ),
    OpenF1Resource.STARTING_GRID: OpenF1EndpointMeta(
        resource=OpenF1Resource.STARTING_GRID,
        kind=EndpointKind.SNAPSHOT,
        sample_rate=None,
        description="Race starting grid with qualifying lap times.",
        polling_hint="Fetch before race session; available after qualifying results.",
    ),
    OpenF1Resource.LAPS: OpenF1EndpointMeta(
        resource=OpenF1Resource.LAPS,
        kind=EndpointKind.EVENT,
        sample_rate="per lap",
        description="Lap times, sector durations, speeds, and mini-sector segments.",
        polling_hint="Poll for new laps via lap_number or date_start filters.",
    ),
}

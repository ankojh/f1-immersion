from enum import Enum


class EndpointKind(str, Enum):
    """How a consumer should treat an OpenF1 resource."""

    TELEMETRY = "telemetry"
    """High-frequency time series (~3–4 Hz). Poll with `date>` cursor filters."""

    STREAMING = "streaming"
    """Regular in-session updates (seconds to minutes). Poll with `date>` cursors."""

    SNAPSHOT = "snapshot"
    """Session-scoped or reference data; fetch once or on session change."""

    EVENT = "event"
    """Discrete records (per lap, pit stop, etc.). Poll for new rows via time/lap filters."""

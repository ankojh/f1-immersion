from typing import Any, Protocol

from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.query import OpenF1Query


class OpenF1ClientPort(Protocol):
    """Outbound port for Formula 1 data providers (OpenF1 implementation today)."""

    def fetch(self, resource: OpenF1Resource, query: OpenF1Query | None = None) -> list[dict[str, Any]]:
        """Fetch records for a resource, applying OpenF1-compatible query parameters."""

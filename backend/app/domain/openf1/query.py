from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OpenF1Query(BaseModel):
    """Filters supported by OpenF1 query strings (pass-through to upstream)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    session_key: int | str | None = None
    meeting_key: int | str | None = None
    driver_number: int | None = None
    lap_number: int | None = None
    date_gt: datetime | None = Field(default=None, alias="date>")
    date_gte: datetime | None = Field(default=None, alias="date>=")
    date_lt: datetime | None = Field(default=None, alias="date<")
    date_lte: datetime | None = Field(default=None, alias="date<=")
    csv: bool | None = None

    def with_since(self, since: datetime) -> "OpenF1Query":
        """Return a copy scoped to rows after `since` (for telemetry/streaming polls)."""
        merged = self.model_dump(exclude_none=True, by_alias=True)
        merged["date>"] = since.isoformat()
        return OpenF1Query.model_validate(merged)

    def to_params(self) -> dict[str, Any]:
        raw = self.model_dump(exclude_none=True, by_alias=True)
        params: dict[str, Any] = {}
        for key, value in raw.items():
            if isinstance(value, datetime):
                params[key] = value.isoformat()
            else:
                params[key] = value
        return params

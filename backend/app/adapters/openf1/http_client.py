from __future__ import annotations

from typing import Any

import httpx

from app.adapters.openf1.exceptions import OpenF1UpstreamError
from app.config import settings
from app.domain.openf1.endpoints import OpenF1Resource
from app.domain.openf1.query import OpenF1Query


class OpenF1HttpAdapter:
    """HTTP adapter for the public OpenF1 REST API."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = (base_url or settings.openf1_base_url).rstrip("/")
        self._timeout = timeout if timeout is not None else settings.openf1_timeout_seconds
        self._client = client
        self._owned_client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client
        if self._owned_client is None:
            self._owned_client = httpx.Client(base_url=self._base_url, timeout=self._timeout)
        return self._owned_client

    def fetch(
        self,
        resource: OpenF1Resource,
        query: OpenF1Query | None = None,
    ) -> list[dict[str, Any]]:
        params = query.to_params() if query else {}
        url = resource.path
        client = self._get_client()
        try:
            response = client.get(url, params=params)
        except httpx.RequestError as exc:
            raise OpenF1UpstreamError(
                f"OpenF1 request failed: {exc}",
                upstream_url=str(exc.request.url) if exc.request else None,
            ) from exc

        if response.status_code >= 400:
            raise OpenF1UpstreamError(
                f"OpenF1 returned {response.status_code} for {url}",
                status_code=response.status_code,
                upstream_url=str(response.request.url),
                response_body=response.text[:1000],
            )

        payload = response.json()
        if not isinstance(payload, list):
            raise OpenF1UpstreamError(f"Unexpected OpenF1 payload for {url}: expected JSON array")
        return payload

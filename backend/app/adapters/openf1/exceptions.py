class OpenF1Error(Exception):
    """Base error for OpenF1 integration."""


class OpenF1UpstreamError(OpenF1Error):
    """OpenF1 API returned an error or unreachable."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        upstream_url: str | None = None,
        response_body: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.upstream_url = upstream_url
        self.response_body = response_body

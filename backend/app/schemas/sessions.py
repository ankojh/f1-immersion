from pydantic import BaseModel


class SessionSummary(BaseModel):
    session_key: int
    meeting_key: int
    session_name: str
    session_type: str
    circuit_short_name: str
    country_name: str
    location: str
    year: int
    date_start: str
    date_end: str
    is_cancelled: bool


class SessionListResponse(BaseModel):
    count: int
    sessions: list[SessionSummary]

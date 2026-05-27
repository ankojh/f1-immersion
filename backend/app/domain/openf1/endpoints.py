from enum import Enum


class OpenF1Resource(str, Enum):
    CAR_DATA = "car_data"
    DRIVERS = "drivers"
    INTERVALS = "intervals"
    LAPS = "laps"
    LOCATION = "location"
    POSITION = "position"
    RACE_CONTROL = "race_control"
    SESSIONS = "sessions"
    SESSION_RESULT = "session_result"
    STARTING_GRID = "starting_grid"

    @property
    def path(self) -> str:
        return f"/v1/{self.value}"

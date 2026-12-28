from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

WASHINGTON = ZoneInfo("America/New_York")

# Capital Bikeshare opened in 2010
FIRST_YEAR, LAST_YEAR = 2010, 2040

EXAMPLE: dict[str, JsonValue] = {
    "starts_at": "2012-06-25T14:00:00",
    "weather": "clear",
    "temperature_c": 28.7,
    "humidity_percent": 43,
    "wind_kmh": 17,
}


class RentalHour(BaseModel):
    """An hour with the units that a person uses."""

    # An unknown field is an error. Pydantic ignores it by default, and a client who sends
    # "feels_like" would believe that the model uses it
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXAMPLE]})

    starts_at: datetime = Field(description="Start of the hour, in the local time of Washington")
    weather: Literal["clear", "cloudy", "rain"] = Field(
        description="clear includes a few clouds, cloudy includes mist, and rain includes snow"
    )
    # 84 is a temperature in Fahrenheit, and these limits catch it
    temperature_c: float = Field(ge=-30, le=45, description="Temperature in °C")
    humidity_percent: float = Field(ge=0, le=100, description="Relative humidity in %")
    wind_kmh: float = Field(ge=0, le=120, description="Wind speed in km/h")

    @field_validator("starts_at")
    @classmethod
    def validate_starts_at(cls, v: datetime) -> datetime:
        # In June, 18:00 in UTC is 14:00 in Washington. Without this conversion the model
        # would put the clients of another time zone in the wrong hour
        if v.tzinfo is not None:
            v = v.astimezone(WASHINGTON).replace(tzinfo=None)
        if not FIRST_YEAR <= v.year <= LAST_YEAR:
            raise ValueError(f"starts_at must be between {FIRST_YEAR} and {LAST_YEAR}")
        return v.replace(minute=0, second=0, microsecond=0)

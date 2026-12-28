from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
    model_validator,
)

Month = Literal[
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip
Weekday = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
YesNo = Literal["Yes", "No"]

# A season begins around the day 21, so March, June, September and December have two seasons
MONTHS_OF_SEASON = {
    "Winter": ("December", "January", "February", "March"),
    "Spring": ("March", "April", "May", "June"),
    "Summer": ("June", "July", "August", "September"),
    "Fall": ("September", "October", "November", "December"),
}

EXAMPLE: dict[str, JsonValue] = {
    "season": "Summer",
    "mnth": "June",
    "hr": 14,
    "holiday": "No",
    "weekday": "Monday",
    "workingday": "Yes",
    "weathersit": 1,
    "temp": 0.78,
    "atemp": 0.697,
    "hum": 0.43,
    "windspeed": 0.2537,
}


class BikeSharingRequest(BaseModel):
    # Swagger fills its form with the example, so the first try of a new client works
    model_config = ConfigDict(json_schema_extra={"examples": [EXAMPLE]})

    season: str = Field(description="Season (Winter/Spring/Summer/Fall)")
    mnth: Month = Field(description="Month name (January, etc.)")
    hr: int = Field(ge=0, le=23, description="Hour of the day")
    holiday: YesNo = Field(description="Yes/No if holiday")
    weekday: Weekday = Field(description="Name of the weekday")
    workingday: YesNo = Field(description="Yes/No if working day")
    weathersit: Literal[1, 2, 3, 4] = Field(description="Weather code")
    temp: float = Field(ge=0, le=1, description="Normalized temperature, (°C + 8) / 47")
    atemp: float = Field(ge=0, le=1, description="Normalized feeling temperature, (°C + 16) / 66")
    hum: float = Field(ge=0, le=1, description="Normalized humidity, % / 100")
    windspeed: float = Field(ge=0, le=1, description="Normalized wind speed, (km/h) / 67")

    @field_validator("season")
    @classmethod
    def validate_season(cls, v: str) -> str:
        allowed = tuple(MONTHS_OF_SEASON)
        if v not in allowed:
            raise ValueError(f"season must be one of {allowed}")
        return v

    @model_validator(mode="after")
    def validate_calendar(self) -> Self:
        if self.mnth not in MONTHS_OF_SEASON[self.season]:
            raise ValueError(f"{self.mnth} isn't a month of {self.season}")

        # For UCI, a working day is a day that is neither a weekend nor a holiday
        day_off = self.weekday in ("Saturday", "Sunday") or self.holiday == "Yes"
        if self.workingday != ("No" if day_off else "Yes"):
            raise ValueError(
                f"workingday can't be '{self.workingday}' on a {self.weekday} "
                f"with holiday '{self.holiday}'"
            )
        return self

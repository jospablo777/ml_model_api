import polars as pl
from polars import DataFrame

from app.models.bike_sharing import BikeSharingRequest
from app.models.rental_hour import RentalHour

WEATHER_CODES = {"clear": 1, "cloudy": 2, "rain": 3}


def req_to_polars(requests: list[BikeSharingRequest]) -> DataFrame:
    # Convert each pydantic model to a dict and load into a Polars DataFrame
    df = pl.DataFrame([req.model_dump() for req in requests])

    # Expected feature order
    df = df.select([
        "season", "mnth", "hr", "holiday", "weekday",
        "workingday", "weathersit", "temp", "atemp", "hum", "windspeed"
    ])  # fmt: skip

    return df


def hours_to_polars(hours: list[RentalHour]) -> DataFrame:
    df = pl.DataFrame([hour.model_dump() for hour in hours])
    # The client writes a word, and the models learned the codes of UCI
    codes = pl.col("weather").replace_strict(WEATHER_CODES, return_dtype=pl.Int64)
    return df.with_columns(weather_code=codes)

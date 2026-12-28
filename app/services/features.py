"""The inputs of our models.

The training and the API share these functions. With a copy in each side, a change in one of
them would give the model numbers that it has never seen, and no error would tell us.
"""

import holidays
import polars as pl

from app.models.rental_hour import FIRST_YEAR, LAST_YEAR

MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip
WEEKDAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")

# The package works out a year the first time that somebody asks for it. We ask for all of them
# when the app starts, so no client has to wait
HOLIDAYS = pl.Series(
    sorted(holidays.country_holidays("US", subdiv="DC", years=range(FIRST_YEAR, LAST_YEAR + 1)))
).implode()


def request_features(requests: pl.DataFrame) -> pl.DataFrame:
    """Add the inputs of our models to the requests of /predict."""
    return requests.with_columns(
        # The request doesn't say the year. The model takes the last one that it knows
        year=pl.lit(None, dtype=pl.Int32),
        month=_position("mnth", MONTHS) + 1,
        hour=pl.col("hr"),
        day_of_week=_position("weekday", WEEKDAYS),
        is_working_day=(pl.col("workingday") == "Yes").cast(pl.Int8),
        is_holiday=(pl.col("holiday") == "Yes").cast(pl.Int8),
        # The data has 3 hours with code 4 (heavy rain), and nobody learns from 3 hours
        weather_code=pl.col("weathersit").clip(upper_bound=3),
        temperature_c=pl.col("temp") * 47 - 8,
        humidity_percent=pl.col("hum") * 100,
        wind_kmh=pl.col("windspeed") * 67,
    )


def hour_features(hours: pl.DataFrame) -> pl.DataFrame:
    """Add the inputs of our models to hours with a date and real units."""
    starts_at = pl.col("starts_at")
    # Polars counts from Monday (1) to Sunday (7), and UCI from Sunday (0) to Saturday (6)
    day_of_week = starts_at.dt.weekday() % 7
    weekend = day_of_week.is_in([0, 6])
    # UCI only marks the holidays that fall from Monday to Friday
    holiday = starts_at.dt.date().is_in(HOLIDAYS) & ~weekend

    return _with_prototype_inputs(
        hours.with_columns(
            year=starts_at.dt.year(),
            # An 8-bit integer ends in 127, and the season needs the month times 100
            month=starts_at.dt.month().cast(pl.Int32),
            hour=starts_at.dt.hour(),
            day_of_week=day_of_week,
            is_working_day=(~weekend & ~holiday).cast(pl.Int8),
            is_holiday=holiday.cast(pl.Int8),
        )
    )


def _with_prototype_inputs(features: pl.DataFrame) -> pl.DataFrame:
    """Add the names and the scales that the prototype learned, so we can always go back to it."""
    month_and_day = pl.col("month") * 100 + pl.col("starts_at").dt.day()
    yes_no = {1: "Yes", 0: "No"}
    return features.with_columns(
        season=pl.when(month_and_day.is_between(321, 620))
        .then(pl.lit("Spring"))
        .when(month_and_day.is_between(621, 922))
        .then(pl.lit("Summer"))
        .when(month_and_day.is_between(923, 1220))
        .then(pl.lit("Fall"))
        .otherwise(pl.lit("Winter")),
        mnth=_name("month", dict(enumerate(MONTHS, start=1))),
        hr=pl.col("hour"),
        holiday=_name("is_holiday", yes_no),
        weekday=_name("day_of_week", dict(enumerate(WEEKDAYS))),
        workingday=_name("is_working_day", yes_no),
        weathersit=pl.col("weather_code"),
        temp=(pl.col("temperature_c") + 8) / 47,
        # Nobody sends the feeling temperature with real units. The real one takes its place,
        # because in our data their correlation is 0.99
        atemp=(pl.col("temperature_c") + 16) / 66,
        hum=pl.col("humidity_percent") / 100,
        windspeed=pl.col("wind_kmh") / 67,
    )


def _name(column: str, names: dict[int, str]) -> pl.Expr:
    return pl.col(column).replace_strict(names, return_dtype=pl.String)


def _position(column: str, names: tuple[str, ...]) -> pl.Expr:
    positions = {name: position for position, name in enumerate(names)}
    return pl.col(column).replace_strict(positions, return_dtype=pl.Int32)

"""Why did the model answer this number?

An explanation compares an hour with the average hour of its month, and shares the difference
among four groups of inputs with Shapley values (Lundberg and Lee, 2017).
"""

from collections.abc import Iterable
from itertools import combinations
from math import comb
from typing import Any

import polars as pl

from app.models.rental_hour import RentalHour
from app.models.responses import (
    Contribution,
    Explanation,
    HourPrediction,
    PastHour,
    SimilarHours,
    WhatIf,
)
from app.services.features import WEEKDAYS, hour_features
from app.services.ml_model import RentalModel
from app.services.predictions import predict_hours
from app.services.requests_to_polars import WEATHER_CODES, hours_to_polars

# Each group has the names of the two models. The inputs of a group change together: with the
# weekday and the working day in two groups, we would ask about Sundays that are working days
GROUPS = {
    "hour": ["hour", "hr"],
    "day": ["day_of_week", "is_working_day", "is_holiday", "weekday", "workingday", "holiday"],
    "temperature": ["temperature_c", "temp", "atemp"],
    "weather": ["weather_code", "humidity_percent", "wind_kmh", "weathersit", "hum", "windspeed"],
}
# Our hour and the average hour have the same time of the year, so it can't explain a difference
TIME_OF_THE_YEAR = ["year", "month", "season", "mnth"]

LIMITS = [
    "The contributions describe the model. They don't prove what causes the rentals.",
    "They compare this hour with its month. With another reference they would change.",
    "Each what-if changes the weather or the temperature. In real life, one brings the other.",
]

# The inputs of our hour, by name
Row = dict[str, Any]


def explain(request: RentalHour, ml_model: RentalModel) -> Explanation:
    row = hour_features(hours_to_polars([request])).row(0, named=True)
    month = same_month(row, ml_model)
    average_hour, bikes = shapley_values(row, month, ml_model)
    values = describe(request, row)

    prediction = predict_hours([request], ml_model)[0]
    compared_with = f"the average hour of {month['starts_at'][0]:%B %Y}"
    contributions = [
        Contribution(group=group, value=values[group], bikes=bikes[group])
        for group in sorted(GROUPS, key=lambda group: abs(bikes[group]), reverse=True)
    ]
    return Explanation(
        prediction=prediction,
        summary=summarize(prediction, compared_with, average_hour, contributions, ml_model),
        compared_with=compared_with,
        average_hour=average_hour,
        contributions=contributions,
        what_if=what_if(request, row, month, ml_model),
        similar_hours=similar_hours(row, ml_model),
        limits=LIMITS,
        model_version=ml_model.version,
    )


def shapley_values(
    row: Row, month: pl.DataFrame, ml_model: RentalModel
) -> tuple[float, dict[str, float]]:
    """Share the difference between our hour and the average hour among the groups."""

    def mean_prediction(groups: Iterable[str]) -> float:
        # All the hours of the month, with these groups copied from our hour
        columns = TIME_OF_THE_YEAR + [column for group in groups for column in GROUPS[group]]
        mixed = month.with_columns(pl.lit(row[column]).alias(column) for column in columns)
        return float(ml_model.predict(mixed).mean())

    means = {
        frozenset(groups): mean_prediction(groups)
        for size in range(len(GROUPS) + 1)
        for groups in combinations(GROUPS, size)
    }
    values = dict.fromkeys(GROUPS, 0.0)
    for known, mean in means.items():
        for group in GROUPS.keys() - known:
            # The bikes that a group adds depend on the groups that arrived before. With this
            # weight, the sum is the average over all the orders of arrival
            weight = 1 / (len(GROUPS) * comb(len(GROUPS) - 1, len(known)))
            values[group] += weight * (means[known | {group}] - mean)
    return means[frozenset()], values


def same_month(row: Row, ml_model: RentalModel) -> pl.DataFrame:
    """The hours of the same month, in the year of our hour or in the closest one that we have."""
    month = pl.col("month") == row["month"]
    return ml_model.hours.filter(pl.col("year") == known_year(row, ml_model), month)


def known_year(row: Row, ml_model: RentalModel) -> int:
    first, last = ml_model.metadata.first_hour.year, ml_model.metadata.last_hour.year
    return min(max(row["year"], first), last)


def what_if(
    request: RentalHour, row: Row, month: pl.DataFrame, ml_model: RentalModel
) -> list[WhatIf]:
    """Ask the model again with another weather or another temperature."""
    changes: dict[str, dict[str, Any]] = {}
    for weather, code in WEATHER_CODES.items():
        hours = month.filter(pl.col("weather_code") == code)
        if weather != request.weather and not hours.is_empty():
            # The rain comes with humid air. A change of the sky alone asks the model about a dry
            # rain, and at 17:00 it takes away 15% of the rentals. The real one takes away 27%
            usual = hours.select(pl.col("humidity_percent", "wind_kmh").median().round())
            changes[weather] = {"weather": weather, **usual.row(0, named=True)}
    changes["5 °C warmer"] = {"temperature_c": request.temperature_c + 5}
    changes["5 °C colder"] = {"temperature_c": request.temperature_c - 5}

    others = [request.model_copy(update=change) for change in changes.values()]
    now, *predictions = predict_hours([request, *others], ml_model)
    return [
        WhatIf(
            change=name,
            value=describe(other, row)["weather" if name in WEATHER_CODES else "temperature"],
            rentals=prediction.rentals,
            difference=prediction.rentals - now.rentals,
        )
        for name, other, prediction in zip(changes, others, predictions, strict=True)
    ]


def similar_hours(row: Row, ml_model: RentalModel) -> SimilarHours | None:
    """Look for hours with the same clock, type of day and sky, and a similar temperature."""
    distance = (pl.col("temperature_c") - row["temperature_c"]).abs()
    similar = ml_model.hours.filter(
        pl.col("year") == known_year(row, ml_model),
        pl.col("hour") == row["hour"],
        pl.col("is_working_day") == row["is_working_day"],
        pl.col("weather_code") == row["weather_code"],
        distance <= 3,
        # An hour of the data can't confirm itself
        pl.col("starts_at") != row["starts_at"],
    ).sort(distance, "starts_at")
    if similar.is_empty():
        return None

    rentals = pl.col("rentals")
    numbers = similar.select(
        count=pl.len(), lowest=rentals.min(), median=rentals.median(), highest=rentals.max()
    )
    closest = similar.select("starts_at", "rentals").head(3)
    return SimilarHours(
        **numbers.row(0, named=True),
        closest=[PastHour(**hour) for hour in closest.iter_rows(named=True)],
    )


def describe(request: RentalHour, row: Row) -> dict[str, str]:
    """What the request says about each group, with words."""
    kind = "holiday" if row["is_holiday"] else "working day" if row["is_working_day"] else "weekend"
    return {
        "hour": f"{request.starts_at:%H:%M}",
        "day": f"{WEEKDAYS[row['day_of_week']]}, {kind}",
        "temperature": f"{request.temperature_c:g} °C",
        "weather": f"{request.weather}, {request.humidity_percent:g}% of humidity, "
        f"wind of {request.wind_kmh:g} km/h",
    }


def summarize(
    prediction: HourPrediction,
    compared_with: str,
    average_hour: float,
    contributions: list[Contribution],
    ml_model: RentalModel,
) -> str:
    """The explanation in a few sentences, for a person who doesn't work with models."""
    start = prediction.starts_at
    first, second = (
        f"the {part.group} ({part.value}) {'adds' if part.bikes > 0 else 'takes away'} "
        f"{abs(part.bikes):.0f}"
        for part in contributions[:2]
    )
    summary = (
        f"We expect {prediction.rentals:.0f} bikes on {start:%A, %B} {start.day}, {start.year} at "
        f"{start:%H:%M}, and between {prediction.low:.0f} and {prediction.high:.0f} in 9 of each "
        f"10 hours like this one. The model expects {average_hour:.0f} in {compared_with}. "
        f"From there, {first}, and {second}."
    )
    if prediction.extrapolated:
        first_hour, last_hour = ml_model.metadata.first_hour, ml_model.metadata.last_hour
        summary += (
            f" The model learned from {first_hour:%B %Y} to {last_hour:%B %Y}, and it doesn't "
            "know how much the service changed after that."
        )
    return summary

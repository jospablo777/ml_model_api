from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer

# With an interval of 170 bikes, the 14 decimals of the model only make the answer harder to read.
# Only the JSON is rounded. The summary has its own rounding, and two of them in a row turn 174.53
# into 174.5 and then into 174
Bikes = Annotated[float, PlainSerializer(lambda bikes: round(bikes, 1), return_type=float)]


class Predictions(BaseModel):
    predictions: list[float] = Field(description="Rentals of each request, in the same order")
    model_version: str = Field(description="Version of the model that answered")


class HourPrediction(BaseModel):
    starts_at: datetime
    rentals: Bikes = Field(description="Expected rentals in the whole system")
    low: Bikes = Field(description="Start of the interval where we expect 9 of each 10 hours")
    high: Bikes = Field(description="End of that interval")
    extrapolated: bool = Field(
        description="True if the hour is outside the period of the training data. The model "
        "doesn't know how much the service changed, so the interval doesn't hold"
    )


class HourPredictions(BaseModel):
    predictions: list[HourPrediction]
    model_version: str


class Contribution(BaseModel):
    group: str = Field(description="Group of related inputs", examples=["weather"])
    value: str = Field(description="What the request says about it")
    bikes: Bikes = Field(description="Bikes that this group adds to the average hour")


class WhatIf(BaseModel):
    change: str = Field(examples=["rain"])
    value: str = Field(examples=["rain, 88% of humidity, wind of 13 km/h"])
    rentals: Bikes = Field(description="Prediction with only this change")
    difference: Bikes


class PastHour(BaseModel):
    starts_at: datetime
    rentals: int


class SimilarHours(BaseModel):
    """What happened in hours like this one. It doesn't use the model."""

    count: int
    lowest: int
    median: Bikes
    highest: int
    closest: list[PastHour] = Field(description="The three with the closest temperature")


class Explanation(BaseModel):
    prediction: HourPrediction
    summary: str = Field(description="The explanation for a person who doesn't work with models")
    compared_with: str = Field(examples=["the average hour of June 2012"])
    average_hour: Bikes = Field(description="Mean prediction of the hours that we compare with")
    contributions: list[Contribution] = Field(
        description="From the biggest to the smallest. The average hour plus all of them is the "
        "prediction (the rounding can move the sum by 0.3)"
    )
    what_if: list[WhatIf]
    similar_hours: SimilarHours | None = Field(description="Null if the data has none")
    limits: list[str] = Field(description="What this explanation can't say")
    model_version: str


class Health(BaseModel):
    status: str = "ok"
    model_version: str

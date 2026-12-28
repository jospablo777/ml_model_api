from datetime import date, datetime

from pydantic import BaseModel, Field


class Grades(BaseModel):
    """The errors of a model, in bikes."""

    rmse: float = Field(description="Root of the mean squared error")
    mae: float = Field(description="Mean of the absolute error")
    bias: float = Field(description="Mean of the prediction minus the reality")
    negatives: int = Field(description="Predictions below zero")


class Interval(BaseModel):
    """The usual errors on the scale of the square root, where all the hours look alike."""

    low: float
    high: float
    coverage: float = Field(description="Share of the hours of the exam inside the interval")


class ModelMetadata(BaseModel):
    """What we need to know about a version. The training writes it, and the API reads it."""

    version: str
    recipe: str
    trained_on: date
    commit: str = Field(description="Commit of the code that trained the model")
    model_file: str

    first_hour: datetime
    last_hour: datetime
    rows: int
    removed_rows: int = Field(description="Hours that broke a rule of the data")
    data_sha256: str
    features: list[str]
    parameters: dict[str, int | float | str]
    packages: dict[str, str]

    folds: Grades = Field(description="Six months of 2012, each one predicted from the past")
    exam: Grades = Field(description="August to December 2012, predicted from the past")
    exam_of_the_table: Grades = Field(description="The same exam for the mean by hour and day")
    interval: Interval


class Production(BaseModel):
    """The version that answers the requests, and the one to go back to."""

    version: str
    previous: str | None = None

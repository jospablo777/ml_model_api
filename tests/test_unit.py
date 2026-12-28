from datetime import datetime

import polars as pl
import pytest
from catboost import CatBoostRegressor

from app.models.bike_sharing import BikeSharingRequest
from app.services.features import hour_features
from app.services.ml_model import load_model
from app.services.requests_to_polars import req_to_polars


# Test load_model function
def test_load_model():
    model_path = "predictive_models/catboost_model_19Dec2024.cbm"
    model = load_model(model_path)

    assert isinstance(model, CatBoostRegressor)  # Veryfy the object type
    assert model.is_fitted()  # Ensure the model is trained


# Test invalid path
def test_load_model_invalid_path():
    invalid_path = "invalid/path/to/model.cbm"

    with pytest.raises(Exception) as excinfo:  # Catch the raised exception
        load_model(invalid_path)

    assert "Model file doesn't exist" in str(excinfo.value)  # Verify error message


# Test conversion (BikeSharingRequest -> DataFrame)
def test_valid_conversion():
    requests = [
        BikeSharingRequest(
            season="Summer", mnth="June", hr=14, holiday="No", weekday="Monday",
            workingday="Yes", weathersit=1, temp=0.78, atemp=0.697, hum=0.43, windspeed=0.2537
        ),
        BikeSharingRequest(
            season="Winter", mnth="December", hr=8, holiday="Yes", weekday="Sunday",
            workingday="No", weathersit=2, temp=0.22, atemp=0.19, hum=0.75, windspeed=0.12
        )
    ]  # fmt: skip
    df = req_to_polars(requests)

    # Check the shape of the DataFrame
    assert df.shape == (2, 11)

    # Check the column names
    assert df.columns == [
        "season", "mnth", "hr", "holiday", "weekday",
        "workingday", "weathersit", "temp", "atemp", "hum", "windspeed"
    ]  # fmt: skip

    # Check some sample values
    assert df[0, "season"] == "Summer"
    assert df[1, "mnth"] == "December"
    assert df[0, "temp"] == 0.78


# Test data integrity. Just to be sure that the data in the pl.DataFrame
# is exactly the same as in the BikeSharingRequest
def test_data_integrity():
    requests = [
        BikeSharingRequest(
            season="Spring", mnth="March", hr=10, holiday="No", weekday="Tuesday",
            workingday="Yes", weathersit=3, temp=0.55, atemp=0.52, hum=0.48, windspeed=0.10
        )
    ]  # fmt: skip
    df = req_to_polars(requests)

    # Check that the values match exactly
    assert df[0, "season"] == "Spring"
    assert df[0, "mnth"] == "March"
    assert df[0, "hr"] == 10
    assert df[0, "holiday"] == "No"
    assert df[0, "weekday"] == "Tuesday"
    assert df[0, "workingday"] == "Yes"
    assert df[0, "weathersit"] == 3
    assert df[0, "temp"] == 0.55
    assert df[0, "atemp"] == 0.52
    assert df[0, "hum"] == 0.48
    assert df[0, "windspeed"] == 0.10


# The dates where a simple rule gives another season, or another type of day
@pytest.mark.parametrize(
    ("day", "is_working_day", "is_holiday", "season"),
    [
        (datetime(2012, 6, 20), 1, 0, "Spring"),  # the last day of spring for UCI
        (datetime(2012, 6, 21), 1, 0, "Summer"),
        (datetime(2012, 7, 4), 0, 1, "Summer"),  # Independence Day, a Wednesday
        (datetime(2012, 4, 16), 0, 1, "Spring"),  # Emancipation Day, only in Washington
        (datetime(2011, 1, 1), 0, 0, "Winter"),  # New Year on a Saturday is only a Saturday
        (datetime(2012, 1, 2), 0, 1, "Winter"),  # and on a Sunday, the holiday goes to Monday
        (datetime(2012, 12, 21), 1, 0, "Winter"),
    ],
)
def test_the_calendar(day, is_working_day, is_holiday, season):
    weather = {"weather_code": 1, "temperature_c": 20.0, "humidity_percent": 50.0, "wind_kmh": 9.0}
    row = hour_features(pl.DataFrame([{"starts_at": day, **weather}])).row(0, named=True)
    assert (row["is_working_day"], row["is_holiday"], row["season"]) == (
        is_working_day,
        is_holiday,
        season,
    )

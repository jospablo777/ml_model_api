from datetime import datetime

import numpy as np
import polars as pl
import pytest

from app.models.rental_hour import RentalHour
from app.services.features import hour_features, request_features
from app.services.ml_model import load_model
from app.services.predictions import predict_hours
from training.data import read_hours

# Read the prototype, the model that the notebook saved
ml_model = load_model("predictive_models/catboost_model_19Dec2024.cbm")


# Test model prediction with a single row
def test_model_single_prediction():
    features = np.array(
        [["Summer", "June", 14, "No", "Monday", "Yes", 1, 0.78, 0.697, 0.43, 0.2537]]
    )
    prediction = ml_model.predict(features)
    assert prediction is not None
    assert isinstance(prediction, np.ndarray)


# Test model prediction with multiple rows
def test_model_multiple_predictions():
    features = np.array(
        [
            ["Summer", "June", 14, "No", "Monday", "Yes", 1, 0.78, 0.697, 0.43, 0.2537],
            ["Summer", "June", 9, "No", "Tuesday", "Yes", 2, 0.65, 0.62, 0.55, 0.19],
        ]
    )
    predictions = ml_model.predict(features)
    assert predictions is not None
    assert isinstance(predictions, np.ndarray)
    assert len(predictions) == 2


# Test model with Polars DataFrame
def test_model_with_polars_dataframe():
    df = pl.DataFrame(
        {
            "season": ["Summer", "Summer"],
            "mnth": ["June", "June"],
            "hr": [14, 9],
            "holiday": ["No", "No"],
            "weekday": ["Monday", "Tuesday"],
            "workingday": ["Yes", "Yes"],
            "weathersit": [1, 2],
            "temp": [0.78, 0.65],
            "atemp": [0.697, 0.62],
            "hum": [0.43, 0.55],
            "windspeed": [0.2537, 0.19],
        }
    )
    features = df.to_numpy()
    predictions = ml_model.predict(features)
    assert predictions is not None
    assert isinstance(predictions, np.ndarray)
    assert len(predictions) == 2
    # CatBoost also reads the DataFrame, and it gets the same numbers
    np.testing.assert_allclose(ml_model.predict(df), predictions)


@pytest.fixture(scope="module")
def hours():
    return read_hours().filter(pl.col("year") == 2012)


# The two contracts have to describe the same hour with the same inputs. If somebody changes one
# of the functions, the model would get inputs that it never saw, and no error would tell us
def test_the_two_contracts_build_the_same_inputs(hours):
    names = ["season", "mnth", "hr", "holiday", "weekday", "workingday", "weathersit"]
    request = hours.select(*names, "temp", "atemp", "hum", "windspeed")
    inputs = ["month", "hour", "day_of_week", "is_working_day", "is_holiday", "weather_code"]
    weather = ["temperature_c", "humidity_percent", "wind_kmh"]
    by_names, by_date = request_features(request), hour_features(hours)
    assert by_names.select(inputs).equals(by_date.select(inputs))
    np.testing.assert_allclose(by_names.select(weather), by_date.select(weather), atol=1e-9)


def test_nobody_rents_a_negative_bike(prototype, new_model, hours):
    assert ml_model.predict(hours.select(prototype.metadata.features)).min() < 0
    assert prototype.predict(hours).min() == 0
    assert new_model.predict(hours).min() > 0


def test_a_request_without_year_gets_the_last_one(new_model, hours):
    without_year = hours.with_columns(year=pl.lit(None, dtype=pl.Int32))
    np.testing.assert_array_equal(new_model.predict(without_year), new_model.predict(hours))


# Things that anybody who has seen the data expects from the model
def test_the_model_knows_the_routine_of_the_city(new_model):
    def rentals(starts_at: str, weather: str = "clear", humidity: float = 50) -> float:
        hour = RentalHour(
            starts_at=datetime.fromisoformat(starts_at),
            weather=weather,
            temperature_c=25,
            humidity_percent=humidity,
            wind_kmh=10,
        )
        return predict_hours([hour], new_model)[0].rentals

    wednesday, sunday, independence_day = "2012-06-20", "2012-06-24", "2012-07-04"
    assert rentals(f"{wednesday}T08") > 2 * rentals(f"{sunday}T08")  # to work
    assert rentals(f"{sunday}T14") > 1.5 * rentals(f"{wednesday}T14")  # to the park
    assert rentals(f"{wednesday}T17") > 10 * rentals(f"{wednesday}T03")  # to bed
    assert rentals(f"{independence_day}T08") < 0.5 * rentals(f"{wednesday}T08")
    # The rain comes with 71% of humidity, and in the data it takes away 27% of the rentals
    assert rentals(f"{wednesday}T17", "rain", 71) < 0.8 * rentals(f"{wednesday}T17")

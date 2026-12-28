from types import SimpleNamespace

import numpy as np
import polars as pl
import pytest
from catboost import Pool

from app.models.rental_hour import EXAMPLE, RentalHour
from app.services import explanations
from app.services.explanations import explain, same_month, shapley_values, similar_hours

HOURS = [
    RentalHour.model_validate({**EXAMPLE, **change})
    for change in (
        {},
        {"starts_at": "2012-01-15T03:00:00", "temperature_c": -6, "weather": "cloudy"},
        {"starts_at": "2011-07-04T17:00:00", "temperature_c": 33, "weather": "rain"},
        {"starts_at": "2026-12-28T08:00:00", "temperature_c": 4, "humidity_percent": 90},
    )
]


def row_of(ml_model, position: int) -> dict:
    return ml_model.hours.row(position, named=True)


# If the parts don't add up to the prediction, the explanation is about another number
@pytest.mark.parametrize("version", ["prototype", "new_model"])
@pytest.mark.parametrize("position", [0, 5_000, 12_345, 17_000])
def test_the_contributions_add_up_to_the_prediction(version, position, request):
    ml_model = request.getfixturevalue(version)
    row = row_of(ml_model, position)
    average_hour, values = shapley_values(row, same_month(row, ml_model), ml_model)
    prediction = ml_model.predict(ml_model.hours[position])[0]
    assert average_hour + sum(values.values()) == pytest.approx(prediction, abs=1e-6)


@pytest.mark.parametrize("hour", HOURS, ids=lambda hour: f"{hour.starts_at:%Y-%m-%d}")
def test_the_answer_adds_up_too(hour, new_model):
    answer = explain(hour, new_model).model_dump(mode="json")
    total = answer["average_hour"] + sum(part["bikes"] for part in answer["contributions"])
    # The JSON has one decimal, and six rounded numbers can move the sum by 0.3
    assert total == pytest.approx(answer["prediction"]["rentals"], abs=0.3)


# We wrote the formula of Shapley ourselves, so we compare it with a program that we didn't write
def test_catboost_gets_the_same_values(new_model, monkeypatch):
    inputs = new_model.metadata.features
    monkeypatch.setattr(explanations, "GROUPS", {name: [name] for name in inputs})
    monkeypatch.setattr(explanations, "TIME_OF_THE_YEAR", [])

    # CatBoost explains the logarithm of the rentals, so our function explains the same here
    def predict(hours: pl.DataFrame) -> np.ndarray:
        return new_model.regressor.predict(hours.select(inputs), prediction_type="RawFormulaVal")

    ours_is_logarithmic = SimpleNamespace(predict=predict)
    reference, hour = new_model.hours[100:130], new_model.hours[12_350]
    average, values = shapley_values(hour.row(0, named=True), reference, ours_is_logarithmic)

    theirs = new_model.regressor.get_feature_importance(
        type="ShapValues",
        data=Pool(hour.select(inputs), label=[0]),
        reference_data=Pool(reference.select(inputs), label=[0] * reference.height),
    )[0]
    np.testing.assert_allclose([*values.values(), average], theirs, atol=1e-9)


# Shapley (1953) calls it the dummy player: who adds nothing gets nothing
def test_an_input_without_effect_gets_zero(new_model, monkeypatch):
    groups = {**explanations.GROUPS, "nothing": ["rentals"]}
    monkeypatch.setattr(explanations, "GROUPS", groups)
    row = row_of(new_model, 12_350)
    _, values = shapley_values(row, same_month(row, new_model), new_model)
    assert values["nothing"] == pytest.approx(0, abs=1e-9)
    assert abs(values["hour"]) > 1


def test_the_what_if_agrees_with_a_new_prediction(new_model):
    answer = explain(HOURS[0], new_model)
    warmer = HOURS[0].model_copy(update={"temperature_c": HOURS[0].temperature_c + 5})
    change = next(change for change in answer.what_if if change.change == "5 °C warmer")
    assert change.rentals == explain(warmer, new_model).prediction.rentals
    assert change.difference == pytest.approx(change.rentals - answer.prediction.rentals, abs=0.05)
    assert [other.change for other in answer.what_if[:2]] == ["cloudy", "rain"]


def test_the_similar_hours_are_similar(new_model):
    row = row_of(new_model, 12_350)
    found = similar_hours(row, new_model)
    assert found is not None
    assert found.lowest <= found.median <= found.highest
    starts = [hour.starts_at for hour in found.closest]
    assert row["starts_at"] not in starts
    closest = new_model.hours.filter(pl.col("starts_at").is_in(starts))
    for column in ("year", "hour", "is_working_day", "weather_code"):
        assert closest[column].unique().to_list() == [row[column]]


def test_an_impossible_hour_has_no_similar_ones(new_model):
    hour = HOURS[0].model_copy(update={"temperature_c": -20})
    assert explain(hour, new_model).similar_hours is None


def test_the_summary_says_when_the_model_guesses(new_model):
    known, unknown = (explain(HOURS[i], new_model).summary for i in (0, 3))
    assert "254 bikes on Monday, June 25, 2012 at 14:00, and between 175 and 348" in known
    assert "doesn't know" not in known
    assert "doesn't know how much the service changed" in unknown

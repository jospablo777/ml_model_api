import shutil

import numpy as np
import polars as pl
import pytest

from app.services.ml_model import read_metadata, read_production
from app.settings import settings
from training import promote
from training.data import UCI_FILE, check, good_hours, read_hours
from training.evaluate import (
    grade,
    predict_exam,
    predict_with_table,
    split_exam,
    split_folds,
)
from training.recipes import POISSON


@pytest.fixture(scope="module")
def hours() -> pl.DataFrame:
    return good_hours(read_hours())


def test_only_one_day_breaks_the_rules():
    broken = check(read_hours())
    # On March 10, 2011 it rained, and the sensor says 0% of humidity in its 22 hours
    assert broken.pop("The humidity is above 0%") == 22
    assert set(broken.values()) == {0}


def test_a_broken_file_stops_the_training(tmp_path):
    copy = tmp_path / UCI_FILE.name
    copy.write_bytes(UCI_FILE.read_bytes()[:-1])
    with pytest.raises(ValueError, match="isn't the file that UCI published"):
        read_hours(copy)


def test_too_many_bad_rows_stop_the_training():
    dry = read_hours().with_columns(
        humidity_percent=pl.when(pl.col("month") == 3).then(0).otherwise("humidity_percent")
    )
    with pytest.raises(ValueError, match="Too many rows break the rules"):
        good_hours(dry)


# With one hour of the future in the training, the exam would give us a grade that we don't deserve
def test_the_training_never_sees_the_future(hours):
    for training, test in [*split_folds(hours), split_exam(hours)]:
        assert training["starts_at"].max() < test["starts_at"].min()


def test_two_trainings_give_the_same_model(hours):
    some_hours = hours[:2_000]
    first, second = (POISSON.train(some_hours) for _ in range(2))
    inputs = some_hours.select(POISSON.features)
    np.testing.assert_array_equal(first.predict(inputs), second.predict(inputs))


# The gate of quality. A change in the data, the features or the recipe can make the model worse
# without any error, and this test trains it again to find out
def test_the_recipe_passes_the_exam(hours):
    exam = grade(predict_exam(POISSON, hours))
    table = grade(predict_with_table(*split_exam(hours)))
    assert exam.rmse < promote.BEAT_THE_TABLE * table.rmse
    assert exam.rmse == pytest.approx(read_metadata("2.0.0").exam.rmse, rel=0.05)


@pytest.fixture
def registry(tmp_path, monkeypatch):
    """A copy of the versions, so the test can change the one in production."""
    copy = shutil.copytree(settings.models_folder, tmp_path / "models")
    monkeypatch.setattr(settings, "models_folder", copy)
    (copy / "production.json").write_text('{"version": "1.0.0"}')
    return copy


def test_a_good_model_gets_promoted_and_there_is_a_way_back(registry):
    promote.promote("2.0.0")
    assert (read_production().version, read_production().previous) == ("2.0.0", "1.0.0")
    promote.rollback()
    assert read_production().version == "1.0.0"


def test_a_worse_model_stays_out(registry):
    promote.promote("2.0.0")
    with pytest.raises(SystemExit, match=r"2\.0\.0 stays in production.*negative predictions"):
        promote.promote("1.0.0")
    assert read_production().version == "2.0.0"


# The same recipe can win by a few decimals of luck
def test_a_tie_stays_out():
    current = read_metadata("2.0.0")
    better = current.exam.model_copy(update={"rmse": current.exam.rmse - 1})
    candidate = current.model_copy(update={"version": "2.0.1", "exam": better})
    assert promote.problems(candidate, current) == [
        f"its error is {better.rmse}, and 2.0.0 has {current.exam.rmse}"
    ]

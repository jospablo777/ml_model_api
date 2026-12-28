"""How good is a recipe? The folds choose it, and the exam grades it.

Run `python -m training.evaluate` to see all the recipes next to each other.
"""

from collections.abc import Iterator
from datetime import datetime
from itertools import pairwise

import numpy as np
import polars as pl

from app.models.model_metadata import Grades, Interval
from training.data import good_hours, read_hours
from training.recipes import POISSON, PROTOTYPE, Recipe

# Each month from February to July 2012 is a fold, and the exam begins in August
MONTHS = [datetime(2012, month, 1) for month in range(2, 9)]
EXAM_STARTS = MONTHS[-1]


def split_folds(hours: pl.DataFrame) -> Iterator[tuple[pl.DataFrame, pl.DataFrame]]:
    """Each month, and all the hours before it to train."""
    starts_at = pl.col("starts_at")
    for start, end in pairwise(MONTHS):
        yield hours.filter(starts_at < start), hours.filter(starts_at >= start, starts_at < end)


def split_exam(hours: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The last five months of 2012, and all the hours before them to train."""
    starts_at = pl.col("starts_at")
    return hours.filter(starts_at < EXAM_STARTS), hours.filter(starts_at >= EXAM_STARTS)


def predict_with(recipe: Recipe, training: pl.DataFrame, test: pl.DataFrame) -> pl.DataFrame:
    predictions = recipe.train(training).predict(test.select(recipe.features))
    return test.with_columns(prediction=predictions)


def predict_with_table(training: pl.DataFrame, test: pl.DataFrame) -> pl.DataFrame:
    """The baseline: the mean of the last year by hour and type of day."""
    keys = ["hour", "is_working_day"]
    last_year = training.filter(pl.col("year") == pl.col("year").max())
    means = last_year.group_by(keys).agg(prediction=pl.col("rentals").mean())
    return test.join(means, on=keys, how="left", maintain_order="left")


def predict_folds(recipe: Recipe, hours: pl.DataFrame) -> pl.DataFrame:
    return pl.concat(predict_with(recipe, before, month) for before, month in split_folds(hours))


def predict_exam(recipe: Recipe, hours: pl.DataFrame) -> pl.DataFrame:
    return predict_with(recipe, *split_exam(hours))


def grade(predicted: pl.DataFrame) -> Grades:
    predictions = predicted["prediction"].to_numpy()
    errors = predictions - predicted["rentals"].to_numpy()
    return Grades(
        rmse=round(float(np.sqrt(np.mean(errors**2))), 1),
        mae=round(float(np.mean(np.abs(errors))), 1),
        bias=round(float(np.mean(errors)), 1),
        negatives=int(np.sum(predictions < 0)),
    )


def find_interval(folds: pl.DataFrame, examined: pl.DataFrame) -> Interval:
    """The errors that leave out 5% of the hours in each side.

    A busy hour has bigger errors than a quiet one. The square root of the rentals has errors
    of a similar size in all of them, so two numbers are enough.
    """
    sides = [0.05, 0.95]
    low, high = np.quantile(root_errors(folds), sides)
    # The exam grades the interval too, with hours that didn't take part in it
    coverage = np.mean((root_errors(examined) >= low) & (root_errors(examined) <= high))

    # After the exam, its errors are the most recent ones that we know
    low, high = np.quantile(root_errors(pl.concat([folds, examined])), sides)
    return Interval(low=round(low, 2), high=round(high, 2), coverage=round(coverage, 3))


def root_errors(predicted: pl.DataFrame) -> np.ndarray:
    predictions = predicted["prediction"].clip(lower_bound=0)
    return (predicted["rentals"].sqrt() - predictions.sqrt()).to_numpy()


def compare() -> pl.DataFrame:
    """Grade the table and the two recipes with the same hours."""
    hours = good_hours(read_hours())
    table_folds = pl.concat(predict_with_table(*split) for split in split_folds(hours))
    candidates = {"table": (table_folds, predict_with_table(*split_exam(hours)))}
    for recipe in (PROTOTYPE, POISSON):
        candidates[recipe.name] = (predict_folds(recipe, hours), predict_exam(recipe, hours))

    return pl.DataFrame(
        {"recipe": name, "folds_rmse": grade(folds).rmse, **grade(examined).model_dump()}
        for name, (folds, examined) in candidates.items()
    )


if __name__ == "__main__":
    print(compare())

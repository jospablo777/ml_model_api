"""Does the model still know the city? Compare its predictions with what happened.

python -m monitoring.report           the version in production
python -m monitoring.report 1.0.0     another version
"""

import argparse
from pathlib import Path

import polars as pl

from app.services.features import hour_features
from app.services.ml_model import RentalModel, load_version, read_production
from monitoring.reality import HOURS_FILE

RESULTS = Path(__file__).with_name("results")

# In 2012 the model predicted 11 months from the past. The total of 10 of them was less than 11%
# away, and all of them had more than 74% of their hours inside the interval
MOST_DIFFERENCE = 0.20
LEAST_INSIDE = 0.70


def compare(hours: pl.DataFrame, ml_model: RentalModel) -> pl.DataFrame:
    """The predictions and the reality of each month."""
    predictions = ml_model.predict(hour_features(hours))
    low, high = ml_model.interval(predictions)
    rentals, prediction = pl.col("rentals"), pl.col("prediction")
    return (
        hours.with_columns(prediction=predictions, low=low, high=high)
        .group_by(month=pl.col("starts_at").dt.truncate("1mo").dt.date())
        .agg(
            rentals=rentals.mean(),
            prediction=prediction.mean(),
            # The total of the month can be right while the hours are wrong
            difference=rentals.sum() / prediction.sum() - 1,
            inside=rentals.is_between("low", "high").mean(),
            error=(rentals - prediction).abs().sum() / rentals.sum(),
        )
        .sort("month")
        .with_columns(alarm=alarm())
    )


def alarm() -> pl.Expr:
    """Ring when two months in a row are strange.

    One strange month can be the weather. The March of 2012 was very warm, and its total was 26%
    above the prediction. In April the model was right again.
    """
    strange = pl.col("difference").abs().gt(MOST_DIFFERENCE) | pl.col("inside").lt(LEAST_INSIDE)
    return strange & strange.shift(1, fill_value=False)


def routine(hours: pl.DataFrame) -> pl.DataFrame:
    """The share of the rentals that each hour has in the working days of each year."""
    working_days = hour_features(hours).filter(pl.col("is_working_day") == 1)
    return (
        working_days.group_by("year", "hour")
        .agg(pl.col("rentals").mean())
        .with_columns(share=pl.col("rentals") / pl.col("rentals").sum().over("year"))
        .sort("year", "hour")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the predictions with what happened")
    parser.add_argument("version", nargs="?", help="by default, the version in production")
    version = parser.parse_args().version or read_production().version
    ml_model, hours = load_version(version), pl.read_parquet(HOURS_FILE)

    months = compare(hours.filter(pl.col("starts_at") > ml_model.metadata.last_hour), ml_model)
    RESULTS.mkdir(exist_ok=True)
    months.write_csv(RESULTS / "months.csv", float_precision=4)
    routine(hours).write_csv(RESULTS / "routine.csv", float_precision=4)
    print(months.tail(12))

    rang = months.filter("alarm")["month"]
    if len(rang):
        # A program that fails sends an email in GitHub Actions, Airflow, Mage and almost any
        # other scheduler. The alarm doesn't need its own
        raise SystemExit(f"The alarm rang in {len(rang)} months. The first one: {rang[0]:%B %Y}")


if __name__ == "__main__":
    main()

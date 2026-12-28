"""What can we do when the alarm rings? Three answers, tested month by month since 2013.

python -m monitoring.policies   (it trains one model for each month)

"frozen" keeps the model of production, "scaled" multiplies its predictions by one number, and
"retrained" trains the same recipe again each month.
"""

import polars as pl

from app.services.features import hour_features
from app.services.ml_model import load_version, read_production
from monitoring.reality import HOURS_FILE
from monitoring.report import RESULTS
from training.recipes import POISSON

# Two years have each season twice. In the older ones, the service was smaller
MONTHS_TO_LEARN = 24


def answer(month: pl.DataFrame, known: pl.DataFrame) -> pl.DataFrame:
    """The predictions of the three policies for one month, with the hours that we know."""
    # How many times more bikes did the city rent in the last month that we know?
    last_month = known.filter(pl.col("month_starts") == pl.col("month_starts").max())
    growth = last_month.select(pl.col("rentals").sum() / pl.col("frozen").sum()).item()

    retrained = POISSON.train(known).predict(month.select(POISSON.features))
    return month.with_columns(scaled=pl.col("frozen") * growth, retrained=retrained)


def test_policies(hours: pl.DataFrame) -> pl.DataFrame:
    """The error of each policy, as a share of the rentals of the month, and the average hours."""
    ml_model = load_version(read_production().version)
    features = hour_features(hours).with_columns(
        month_starts=pl.col("starts_at").dt.truncate("1mo").dt.date()
    )
    features = features.with_columns(frozen=ml_model.predict(features))

    answers = []
    months = features.partition_by("month_starts", maintain_order=True)
    for i, month in enumerate(months):
        if month["starts_at"][0] <= ml_model.metadata.last_hour:
            continue
        # The trips of a month appear around the day 5 of the next one. On the first of March,
        # the newest month that we know is January
        known = pl.concat(months[max(0, i - 1 - MONTHS_TO_LEARN) : i - 1])
        answers.append(answer(month, known))

    policies = pl.col("frozen", "scaled", "retrained")
    return (
        pl.concat(answers)
        .group_by(month="month_starts")
        .agg(
            (policies - pl.col("rentals")).abs().sum() / pl.col("rentals").sum(),
            pl.col("rentals").mean(),
            policies.mean().name.suffix("_prediction"),
        )
        .sort("month")
    )


if __name__ == "__main__":
    errors = test_policies(pl.read_parquet(HOURS_FILE))
    errors.write_csv(RESULTS / "policies.csv", float_precision=4)
    years = errors.group_by(year=pl.col("month").dt.year()).agg(
        pl.col("frozen", "scaled", "retrained").mean()
    )
    print(years.sort("year"))

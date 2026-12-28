"""The recipes that we compare. A recipe has everything that we need to repeat a model."""

from dataclasses import dataclass, field

import polars as pl
from catboost import CatBoostRegressor


@dataclass(frozen=True)
class Recipe:
    name: str
    features: list[str]
    parameters: dict[str, int | float | str]
    categories: list[str] = field(default_factory=list)

    def train(self, hours: pl.DataFrame) -> CatBoostRegressor:
        model = CatBoostRegressor(
            **self.parameters,
            random_seed=0,
            verbose=False,
            # Without this line, CatBoost leaves a folder with its logs in the project
            allow_writing_files=False,
        )
        return model.fit(
            hours.select(self.features), hours["rentals"], cat_features=self.categories
        )


PROTOTYPE_FEATURES = [
    "season", "mnth", "hr", "holiday", "weekday", "workingday",
    "weathersit", "temp", "atemp", "hum", "windspeed",
]  # fmt: skip

PROTOTYPE = Recipe(
    name="prototype",
    features=PROTOTYPE_FEATURES,
    categories=["season", "mnth", "holiday", "weekday", "workingday"],
    parameters={"loss_function": "RMSE", "iterations": 1000, "learning_rate": 0.1, "depth": 6},
)

POISSON_FEATURES = [
    "year", "month", "hour", "day_of_week", "is_working_day", "is_holiday",
    "weather_code", "temperature_c", "humidity_percent", "wind_kmh",
]  # fmt: skip

POISSON = Recipe(
    name="poisson",
    features=POISSON_FEATURES,
    parameters={
        # The rentals are counts. With this loss no prediction is negative
        "loss_function": "Poisson",
        "iterations": 1000,
        "learning_rate": 0.1,
        # The best of the folds. With depth 6 their error goes from 59 to 62 bikes
        "depth": 3,
        # CatBoost adds noise to the choice of each split. With that noise, a computer with
        # more threads trained another model, and some hours changed by more than 60 bikes
        "bootstrap_type": "No",
        "random_strength": 0,
    },
)

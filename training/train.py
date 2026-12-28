"""Train a new version of the model: python -m training.train 2.0.0"""

import argparse
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import version as version_of
from pathlib import Path

import numpy as np

from app.models.model_metadata import ModelMetadata
from app.services.ml_model import load_version
from app.settings import settings
from training.data import UCI_SHA256, good_hours, read_hours
from training.evaluate import (
    find_interval,
    grade,
    predict_exam,
    predict_folds,
    predict_with_table,
    split_exam,
)
from training.recipes import POISSON, Recipe

MODEL_CARD = Path(__file__).with_name("model_card.md")
# The API works out the rest of the inputs with the same function that the training uses
HOUR_COLUMNS = [
    "starts_at", "weather_code", "temperature_c", "humidity_percent", "wind_kmh", "rentals",
]  # fmt: skip


def train(version: str, recipe: Recipe = POISSON) -> ModelMetadata:
    folder = settings.models_folder / version
    if folder.exists():
        raise SystemExit(
            f"{version} already exists. Choose another number, a version never changes"
        )

    all_hours = read_hours()
    hours = good_hours(all_hours)

    first_hour, last_hour = hours["starts_at"].sort()[[0, -1]]

    folds, examined = predict_folds(recipe, hours), predict_exam(recipe, hours)
    metadata = ModelMetadata(
        version=version,
        recipe=recipe.name,
        trained_on=datetime.now(UTC).date(),
        commit=commit(),
        model_file="model.cbm",
        first_hour=first_hour,
        last_hour=last_hour,
        rows=hours.height,
        removed_rows=all_hours.height - hours.height,
        data_sha256=UCI_SHA256,
        features=recipe.features,
        parameters=recipe.parameters,
        packages={
            "python": platform.python_version(),
            **{name: version_of(name) for name in ("catboost", "polars")},
        },
        folds=grade(folds),
        exam=grade(examined),
        exam_of_the_table=grade(predict_with_table(*split_exam(hours))),
        interval=find_interval(folds, examined),
    )

    # The exam already graded the recipe. The final model learns from its months too, because
    # the most recent hours are the ones that look more like the future
    regressor = recipe.train(hours)

    folder.mkdir(parents=True)
    regressor.save_model(str(folder / metadata.model_file))
    hours.select(HOUR_COLUMNS).write_parquet(folder / "hours.parquet", compression_level=22)
    (folder / "metadata.json").write_text(metadata.model_dump_json(indent=2) + "\n")
    (folder / "model_card.md").write_text(model_card(metadata))

    # The API will read these files, so they have to give the predictions of the model in memory
    saved = load_version(version).predict(hours)
    np.testing.assert_allclose(saved, regressor.predict(hours.select(recipe.features)))
    return metadata


def model_card(metadata: ModelMetadata) -> str:
    """Fill the card with the numbers of the metadata, so that they always agree."""
    inputs = ", ".join(f"`{name}`" for name in metadata.features)
    return MODEL_CARD.read_text().format_map({**metadata.model_dump(), "inputs": inputs})


def commit() -> str:
    """The commit of this code, with "-dirty" if some change isn't in Git yet."""
    command = ["git", "describe", "--always", "--dirty", "--exclude=*"]
    return subprocess.run(command, capture_output=True, text=True).stdout.strip() or "unknown"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="number of the new version, like 2.0.0")
    metadata = train(parser.parse_args().version)
    print(f"Exam: {metadata.exam.rmse} bikes. The table: {metadata.exam_of_the_table.rmse}")


if __name__ == "__main__":
    main()

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

import numpy as np
import polars as pl
from catboost import CatBoostRegressor
from fastapi import Depends

from app.models.model_metadata import ModelMetadata, Production
from app.services.features import hour_features
from app.settings import settings


def load_model(model_path: str) -> CatBoostRegressor:
    model = CatBoostRegressor()
    model.load_model(model_path)
    return model


@dataclass(frozen=True)
class RentalModel:
    """A version of the model, with all that it needs to answer and to explain."""

    metadata: ModelMetadata
    regressor: CatBoostRegressor
    hours: pl.DataFrame

    @property
    def version(self) -> str:
        return self.metadata.version

    def predict(self, features: pl.DataFrame) -> np.ndarray:
        """Predict the rentals of each row, in bikes."""
        # CatBoost puts an unknown year next to the first one, and 2011 had 39% fewer rentals
        known = features.with_columns(pl.col("year").fill_null(self.metadata.last_hour.year))
        # CatBoost reads the tables of Polars too, and it takes twice the time
        predictions = self.regressor.predict(known.select(self.metadata.features).to_numpy())
        # The prototype has some predictions below zero
        return np.clip(predictions, 0, None)

    def extrapolates(self, starts_at: datetime) -> bool:
        return not self.metadata.first_hour <= starts_at <= self.metadata.last_hour

    def interval(self, predictions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The range where we expect 9 of each 10 hours."""
        roots, errors = np.sqrt(predictions), self.metadata.interval
        return np.clip(roots + errors.low, 0, None) ** 2, (roots + errors.high) ** 2


def read_production() -> Production:
    file = settings.models_folder / "production.json"
    return Production.model_validate_json(file.read_text())


def read_metadata(version: str) -> ModelMetadata:
    file = settings.models_folder / version / "metadata.json"
    return ModelMetadata.model_validate_json(file.read_text())


def load_version(version: str) -> RentalModel:
    metadata = read_metadata(version)
    folder = settings.models_folder / version
    return RentalModel(
        metadata=metadata,
        regressor=load_model(str(folder / metadata.model_file)),
        # The explanations compare each request with the hours that the model learned
        hours=hour_features(pl.read_parquet(folder / "hours.parquet")),
    )


def get_model() -> RentalModel:
    ml_model = load_version(settings.model_version or read_production().version)
    # If the model and its metadata don't agree, the app stops here, before a client finds out
    ml_model.predict(ml_model.hours[:1])
    return ml_model


# With the scope "lifespan", FastAPI loads the model once, before the first request, and all the
# requests share it. Without the scope, each request would read the files again
ModelDep = Annotated[RentalModel, Depends(get_model, scope="lifespan")]

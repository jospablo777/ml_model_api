from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """The values that change between computers. An environment variable replaces each one."""

    models_folder: Path = Path(__file__).parents[1] / "predictive_models"
    # Without a value, the API uses the version of predictive_models/production.json.
    # MODEL_VERSION=1.0.0 brings the prototype back without building another image
    model_version: str | None = None


settings = Settings()

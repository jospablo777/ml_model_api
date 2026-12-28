from fastapi import APIRouter

from app.models.model_metadata import ModelMetadata
from app.models.responses import Health
from app.services.ml_model import ModelDep

router = APIRouter(tags=["Status"])


# Docker calls this endpoint every 30 seconds. FastAPI loads the model before it opens the door,
# so an answer means that the service is alive and that it can predict
@router.get("/health", summary="Is the service ready?")
async def health(ml_model: ModelDep) -> Health:
    return Health(model_version=ml_model.version)


@router.get("/model", summary="Data, recipe and errors of the model that answers")
async def model(ml_model: ModelDep) -> ModelMetadata:
    return ml_model.metadata

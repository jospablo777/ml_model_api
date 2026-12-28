from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.models.bike_sharing import BikeSharingRequest  # Pydantic data model (data validation)
from app.models.rental_hour import RentalHour
from app.models.responses import HourPredictions, Predictions
from app.services.features import request_features
from app.services.ml_model import ModelDep
from app.services.predictions import predict_hours
from app.services.requests_to_polars import req_to_polars

router = APIRouter(tags=["Predictions"])


# Defines a POST endpoint for predictions
@router.post(
    "/predict",
    summary="Predict bike rentals",
    description="Takes input data and returns amount rental predictions (regression).",
)
def predict_rentals(requests: list[BikeSharingRequest], ml_model: ModelDep) -> Predictions:
    """
    Predict bike rentals based on input features.

    Args:
        requests (list[BikeSharingRequest]): A list of input data objects.
        ml_model (RentalModel): The predictive model, FastAPI brings it.

    Returns:
        Predictions: The predictions as a list, and the version of the model.
    """

    # Handles the case when an empty list is posted
    if not requests:
        raise HTTPException(status_code=422, detail="The request is empty")

    # Convert each pydantic model to a dict and load into a Polars DataFrame
    df = req_to_polars(requests)

    # Instances to predict
    features = request_features(df)

    # Make predictions
    predictions = ml_model.predict(features)

    return Predictions(predictions=predictions.tolist(), model_version=ml_model.version)


@router.post("/v2/predict", summary="Predict bike rentals with a date and real units")
def predict_with_real_units(
    hours: Annotated[list[RentalHour], Field(min_length=1)], ml_model: ModelDep
) -> HourPredictions:
    return HourPredictions(
        predictions=predict_hours(hours, ml_model), model_version=ml_model.version
    )

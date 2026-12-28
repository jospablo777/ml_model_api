from app.models.rental_hour import RentalHour
from app.models.responses import HourPrediction
from app.services.features import hour_features
from app.services.ml_model import RentalModel
from app.services.requests_to_polars import hours_to_polars


def predict_hours(hours: list[RentalHour], ml_model: RentalModel) -> list[HourPrediction]:
    rentals = ml_model.predict(hour_features(hours_to_polars(hours)))
    low, high = ml_model.interval(rentals)
    return [
        HourPrediction(
            starts_at=hour.starts_at,
            rentals=rentals[i],
            low=low[i],
            high=high[i],
            extrapolated=ml_model.extrapolates(hour.starts_at),
        )
        for i, hour in enumerate(hours)
    ]

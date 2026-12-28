from collections.abc import Iterator

from fastapi import APIRouter, Depends

from app.models.rental_hour import RentalHour
from app.models.responses import Explanation
from app.services.explanations import explain
from app.services.ml_model import ModelDep

router = APIRouter(tags=["Explanations"])


def take_a_turn() -> Iterator[None]:
    yield


# Only four explanations at a time, the rest wait outside of the threads. Without this limit, 100
# clients took all the threads, and /predict went from 1 to 350 milliseconds
# (benchmarks/explanations.py)
Turn = Depends(take_a_turn, scope="function", max_concurrency=4)


# One hour in each request, because a person reads one explanation at a time
@router.post("/v2/explain", summary="Explain the prediction of one hour", dependencies=[Turn])
def explain_hour(hour: RentalHour, ml_model: ModelDep) -> Explanation:
    return explain(hour, ml_model)

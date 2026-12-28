"""How long do the other clients wait while the model works?

python -m benchmarks.event_loop

One client sends 150,000 rows. While the model works, a new client asks for `GET /` every 50
milliseconds. We do it twice with the same function, once with `async def` and once with `def`.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor

import polars as pl
from fastapi import FastAPI

from app.models.bike_sharing import EXAMPLE, BikeSharingRequest
from app.models.responses import Predictions
from app.routes.predictions import predict_rentals
from app.services.ml_model import ModelDep
from benchmarks.server import ask, running, save

ROWS = 150_000
CLIENTS = 24
SECONDS_BETWEEN_CLIENTS = 0.05

# This app has no limit for the size of a request, and the real one has it
app = FastAPI(dependencies=[ModelDep])


@app.get("/")
async def index() -> str:
    return "Your table is ready"


@app.post("/async-def")
async def in_the_event_loop(requests: list[BikeSharingRequest], ml_model: ModelDep) -> Predictions:
    return predict_rentals(requests, ml_model)


@app.post("/def")
def in_a_thread(requests: list[BikeSharingRequest], ml_model: ModelDep) -> Predictions:
    return predict_rentals(requests, ml_model)


def measure(path: str, body: bytes) -> list[dict[str, float | str]]:
    with ThreadPoolExecutor(CLIENTS + 1) as clients:
        start = time.perf_counter()
        prediction = clients.submit(ask, path, body)
        waits = []
        for number in range(1, CLIENTS + 1):
            arrival = number * SECONDS_BETWEEN_CLIENTS
            time.sleep(max(0, start + arrival - time.perf_counter()))
            waits.append((arrival, clients.submit(ask, "/")))
        took = prediction.result()
        return [
            {"endpoint": path.strip("/"), "arrived": arrival, "waited": wait.result(), "took": took}
            for arrival, wait in waits
        ]


if __name__ == "__main__":
    body = json.dumps([EXAMPLE] * ROWS).encode()
    # The prototype reads text, and it needs more time than the version 2.0.0
    with running("benchmarks.event_loop:app", MODEL_VERSION="1.0.0"):
        waits = save(measure("/async-def", body) + measure("/def", body), "event_loop")
    longest = pl.col("waited").max().alias("longest wait")
    print(waits.group_by("endpoint", maintain_order=True).agg(longest, pl.col("took").first()))

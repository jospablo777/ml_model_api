"""How long does a prediction wait while other clients ask for explanations?

python -m benchmarks.explanations

An explanation needs more work than a prediction. 100 clients ask for explanations without a
pause, and one client asks for a prediction every 20 milliseconds.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor

import polars as pl

from app.main import app
from app.models.bike_sharing import EXAMPLE
from app.models.rental_hour import EXAMPLE as HOUR
from app.routes.explanations import explain_hour
from benchmarks.server import ask, running, save

CLIENTS = 100
SECONDS = 5

# The same function without its turns
app.post("/without-limit")(explain_hour)


def measure(path: str) -> list[dict[str, float | str]]:
    hour, request = json.dumps(HOUR).encode(), json.dumps([EXAMPLE]).encode()
    end = time.perf_counter() + SECONDS

    def explain_until_the_end() -> int:
        count = 0
        while time.perf_counter() < end:
            ask(path, hour)
            count += 1
        return count

    with ThreadPoolExecutor(CLIENTS) as clients:
        counts = [clients.submit(explain_until_the_end) for _ in range(CLIENTS)]
        waits = []
        while time.perf_counter() < end:
            waits.append(ask("/predict", request))
            time.sleep(0.02)
        explained = sum(count.result() for count in counts)
    return [{"endpoint": path, "prediction": w, "explained": explained / SECONDS} for w in waits]


if __name__ == "__main__":
    with running("benchmarks.explanations:app"):
        alone = [
            {
                "endpoint": "nobody",
                "prediction": ask("/predict", json.dumps([EXAMPLE]).encode()),
                "explained": 0.0,
            }
            for _ in range(200)
        ]
        table = save(alone + measure("/without-limit") + measure("/v2/explain"), "explanations")
    seconds = pl.col("prediction")
    print(
        table.group_by("endpoint", maintain_order=True).agg(
            (seconds.median() * 1000).round(1).alias("median ms"),
            (seconds.quantile(0.95) * 1000).round(1).alias("p95 ms"),
            pl.col("explained").first().alias("explanations per second"),
        )
    )

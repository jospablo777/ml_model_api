"""A real server for the benchmarks.

A TestClient shares its process with the app, and here we want to know how the app behaves when
its clients are somewhere else.
"""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import polars as pl

RESULTS = Path(__file__).with_name("results")

# The system chooses a free port. If we choose one, another program can already have it, and we
# would measure that program
with socket.create_server(("127.0.0.1", 0)) as free:
    PORT = free.getsockname()[1]
URL = f"http://127.0.0.1:{PORT}"


def ask(path: str, body: bytes | None = None) -> float:
    """The seconds until the answer arrives."""
    request = Request(URL + path, body, {"Content-Type": "application/json"})
    start = time.perf_counter()
    with urlopen(request, timeout=120) as response:
        response.read()
    return time.perf_counter() - start


@contextmanager
def running(app: str, **environment: str) -> Generator[None]:
    """Start the app, wait until it answers, and stop it at the end."""
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", app, "--port", str(PORT), "--log-level", "error"],
        env={**os.environ, **environment},
        stdout=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            try:
                ask("/")
                break
            except URLError:
                time.sleep(0.1)
        yield
    finally:
        server.terminate()
        server.wait()


def save(rows: list[dict[str, float | str]], name: str) -> pl.DataFrame:
    table = pl.DataFrame(rows)
    RESULTS.mkdir(exist_ok=True)
    table.write_csv(RESULTS / f"{name}.csv", float_precision=4)
    return table

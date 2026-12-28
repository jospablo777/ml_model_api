"""One line of JSON for each request, so that a program can filter and count them."""

import json
import logging
import sys
from datetime import UTC, datetime
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("app.requests")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        time = datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds")
        return json.dumps(
            {"time": time, "level": record.levelname, **getattr(record, "request", {})}
        )


class RequestLog:
    """Log the method, the path, the status and the time of each request."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # The lifespan of the app comes through here too, and it isn't a request
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = perf_counter()
        # If the app fails before the answer starts, the client gets a 500
        status = 500

        async def send_and_remember(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_and_remember)
        finally:
            request = {
                "method": scope["method"],
                "path": scope["path"],
                "status": status,
                "milliseconds": round((perf_counter() - start) * 1000, 1),
            }
            logger.info("request", extra={"request": request})


def configure_logs() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class BodyLimit:
    """Stop reading a request when it passes the limit.

    FastAPI has `max_body_size` for this. Its answer is plain text, and a client that reads all
    our errors as JSON would fail with that one.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        received = 0

        async def receive_and_count() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_bytes:
                raise HTTPException(413, f"The limit is {self.max_bytes // 1024} KB")
            return message

        await self.app(scope, receive_and_count, send)

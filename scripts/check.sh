#!/bin/sh
# All the checks of the project. GitHub Actions runs this same file, so if it passes in your
# computer it passes there too.
set -e
cd "$(dirname "$0")/.."

# --locked fails if pyproject.toml asks for something that isn't in uv.lock
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run python -m communication.check_code
uv run pytest --cov=app --cov=monitoring --cov=training

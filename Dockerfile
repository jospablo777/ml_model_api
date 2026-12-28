# Use an official Python runtime as a parent image
FROM python:3.14-slim AS builder

# This first stage installs the packages. uv stays here, because the API doesn't need it to run
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv

# Set the working directory in the container
WORKDIR /api_app

# Copy the list of packages into the container. The code comes later, so a change in the code
# doesn't install the packages again
COPY pyproject.toml uv.lock ./

# Install dependencies. Without the compiled bytecode, the API takes twice the time to start
RUN uv sync --locked --no-dev --no-cache --compile-bytecode

# The second stage is the image that we publish, with only what the API needs
FROM python:3.14-slim
WORKDIR /api_app
COPY --from=builder /api_app/.venv .venv
ENV PATH="/api_app/.venv/bin:$PATH"

# Our tables have a few rows, and Polars is slower when many threads share them
ENV POLARS_MAX_THREADS=1

# Copy the project files into the container
COPY app app
COPY predictive_models predictive_models

# Without this line the API runs as root, and so does anybody who finds a hole in it
USER nobody

# Whoever finds the image in Docker Hub can reach its code
LABEL org.opencontainers.image.source="https://github.com/jospablo777/ml_model_api"

# Expose port 80 for external access
EXPOSE 80

# Docker asks for the health of the API, and marks the container when it doesn't answer
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=1s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://localhost/health')"]

# Run the FastAPI app with Uvicorn. The app writes its own line for each request
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80", "--no-access-log"]

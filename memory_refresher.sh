# I use this file to keep track of important commands to be run in the terminal for manual testing (so I don't forget).

# Creates the virtual environment with the versions of uv.lock, and activates it
uv sync
source .venv/bin/activate

# Starts a Uvicorn server and points it to the FastAPI application object named app
uvicorn app.main:app --host 127.0.0.1 --port 8000

# Reloads the server upon changes in the app code
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Answers with the prototype, without a change in any file
MODEL_VERSION=1.0.0 uvicorn app.main:app --host 127.0.0.1 --port 8000

# Documents the current libraries in the venv and their versions, then store that into uv.lock
uv lock

# Looks for newer versions of all of them
uv lock --upgrade && uv sync

# Run tests within the folder tests/
pytest tests/

# All the checks, the same ones as in GitHub Actions
scripts/check.sh

# Builds the image, starts it and asks it for a prediction
docker build -t bike-rental-prediction-api .
scripts/smoke_test.sh bike-rental-prediction-api

# Grades the recipes, trains a version, asks for its place in production, and goes back
python -m training.evaluate
python -m training.train 2.1.0
python -m training.promote 2.1.0
python -m training.promote --rollback

# Compares the predictions with what happened after 2012. The first one downloads 1.6 GB
python -m monitoring.reality 2013
python -m monitoring.report
python -m monitoring.policies

# Measures how long the other clients wait
python -m benchmarks.event_loop
python -m benchmarks.explanations

# Draws the diagrams, and takes the capture of Swagger (the API has to be running)
uv run communication/diagrams/draw.py
uv run communication/screens.py

# Renders the article in docs/
uv run --group article quarto render communication

# Publishes the version 1.0.0 of the image, with the workflow
git tag v1.0.0
git push origin v1.0.0

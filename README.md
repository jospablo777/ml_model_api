# Bike Rentals Prediction API

This project is a **machine learning microservice** that predicts bike rentals using a CatBoost regression model. The service is built with [**FastAPI**](https://fastapi.tiangolo.com/) and serves as an example of how to deploy an ML model as an API. Please inspect [this notebook](https://github.com/jospablo777/ml_model_api/blob/main/notebooks/eda_and_toy_model.ipynb) to learn more about the underlying problem we are trying to solve and the prototype of the ML model that makes the inferences in this API.

<picture>
  <source media="(min-width: 600px) and (prefers-color-scheme: light)" srcset="communication/img/diagrams/model_life-light.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="communication/img/diagrams/model_life-phone-light.svg">
  <source media="(min-width: 600px) and (prefers-color-scheme: dark)" srcset="communication/img/diagrams/model_life-dark.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: dark)" srcset="communication/img/diagrams/model_life-phone-dark.svg">
  <img src="communication/img/diagrams/model_life-light.svg" alt="A circle with eight stations. The data passes its checks, the training follows a recipe, the exam compares the model with a table, and the version stores the model with its grades. The promotion decides if the version goes to production, where the API answers. The monitoring compares the predictions with the reality, and when the alarm rings we train again. From production there is a way back to the previous version.">
</picture>

The project demonstrates the integration of several modern tools and frameworks, including:
- **FastAPI**: For building the RESTful API.
- **CatBoost**: For inference and running the predictive ML model.
- **Docker**: For containerization and deployment.
- **uv**: For installing Python and the same packages in every computer.
- **GitHub Actions**: For testing each change and publishing the image.

Please check [this article](https://jospablo777.github.io/ml_model_api) to learn how to build an application like this.

## Features
- **Prediction Endpoint**: Exposes a `/predict` endpoint to predict bike rentals based on input features such as season, temperature, and weather conditions.
- **Scalability**: The project is containerized using Docker, making it easy to deploy and scale.
- **Extensibility**: Can be extended to include new features or models.
- **Real units**: `/v2/predict` receives a date, degrees Celsius and km/h, and its answer has an interval.
- **Explanations**: `/v2/explain` says how many bikes the day, the hour, the weather and the temperature add or take away.
- **Versions**: A new model has to pass an exam before it answers requests, and one command brings the previous one back.
- **Monitoring**: We compare the predictions with the real trips of Capital Bikeshare, until November 2026.

---

## Project Structure

```
ml_model_api/
├── .github/
│   └── workflows/
│       └── main.yml           # GitHub Actions workflow for CI/CD
├── app/
│   ├── models/
│   │   ├── bike_sharing.py    # Pydantic models for input validation
│   │   ├── rental_hour.py     # The same, with a date and real units
│   │   ├── model_metadata.py  # The data, recipe and errors of each predictive model
│   │   └── responses.py       # The answers of the API
│   ├── routes/                # One file for each group of endpoints
│   ├── services/              # Services
│   │   ├── explanations.py    # The reasons of a prediction
│   │   ├── features.py        # From an hour and its weather to the inputs of the model
│   │   └── ml_model.py        # Tools for handling saved predictive models
│   ├── settings.py            # What changes between computers
│   └── main.py                # Main FastAPI application
├── benchmarks/                # The measurements of the article
├── communication/             # Contains the code to generate the tutorial article (Quarto)
├── data/
│   ├── bike_sharing_dataset.zip    # The hours of 2011 and 2012, by UCI
│   ├── features_api_test_data.csv  # CSV file for testing API inputs
│   └── target_api_test_data.csv    # CSV file for testing API outputs
├── docs/                      # Tutorial article (web page)
├── monitoring/
│   ├── reality.py             # Downloads the trips and the weather since 2011
│   ├── report.py              # Compares them with the predictions, and rings the alarm
│   └── policies.py            # What we can do when it rings
├── notebooks/
│   └── eda_and_toy_model.ipynb  # Exploratory data analysis and model experimentation
├── predictive_models/
│   ├── 1.0.0/                 # Metadata and model card of the prototype
│   ├── 2.0.0/                 # The model, its hours, its metadata and its model card
│   ├── catboost_model_19Dec2024.cbm # CatBoost model file
│   └── production.json        # The version that answers the requests
├── scripts/
│   ├── check.sh               # All the checks of the project
│   └── smoke_test.sh          # Starts the image and asks it for a prediction
├── tests/
│   ├── requests_examples.sh   # Example API requests
│   ├── test_api.py            # Integration tests for API endpoints
│   ├── test_explanations.py   # Tests for the parts of an explanation
│   ├── test_inference.py      # Tests for ML model inference
│   ├── test_monitoring.py     # Tests for the alarm
│   ├── test_training.py       # Tests for the data and the exam of the model
│   └── test_unit.py           # Unit tests for core components
├── training/
│   ├── data.py                # Reads the hours and checks them
│   ├── recipes.py             # The inputs and the parameters of each model
│   ├── evaluate.py            # The exam
│   ├── train.py               # Creates a version
│   └── promote.py             # Decides which version answers
├── .venv/                     # Virtual environment for Python dependencies
├── .gitignore                 # Git ignore rules
├── Dockerfile                 # Dockerfile for containerization
├── LICENSE                    # Project license
├── README.md                  # Project documentation
├── memory_refresher.sh        # So I don't forget things
├── pyproject.toml             # Python dependencies
└── uv.lock                    # The exact version of each dependency
```

## Installation

### Prerequisites
- Python 3.14
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (it also installs Python)
- Docker (for containerization)
- Linux (I used Ubuntu 24.04) or macOS

---

### Using the Pre-Built Docker Image

The easiest way to use this application is by pulling and running the pre-built Docker image from Docker Hub. Follow these steps:

#### Step 1: Pull the Image from Docker Hub
Run the following command to download the image:
```bash
docker pull jospablo777/ml-model-api:latest
```
#### Step 2: Run the Docker Container
Start the container with the following command:
```bash
docker run -d -p 8000:80 --name bike-sharing-api jospablo777/ml-model-api:latest
```

#### Step 3: Access the API
The API will be accessible at:

- Base URL: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

You can now send requests to the API, such as `POST` requests to `/predict` for bike rental predictions.

### If you want to run the app locally

#### Step 1: Clone the Repository
```bash
git clone https://github.com/jospablo777/ml_model_api.git
cd ml_model_api
```
#### Step 2: Set up the environment
Install the dependencies in your virtual environment once you're in the project's folder.
```bash
uv sync                   # Create a virtual environment called .venv with the required libraries
source .venv/bin/activate # Activate the environment
```

#### Step 3: Start the API

Run the API locally using `uvicorn`:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`fastapi dev` does the same with less typing. If the container of the previous section is still running, it has the port 8000, so stop it before (`docker stop bike-sharing-api`).

#### Step 4: Access the API

- API Root: http://127.0.0.1:8000/
- Swagger UI (API Documentation): http://127.0.0.1:8000/docs
- ReDoc (Alternative Documentation): http://127.0.0.1:8000/redoc


### Building and running locally in Docker
If you want to continue with the process and build the Docker image yourself, continue with these steps after exiting the app with `Ctrl+C`.

#### Step 5: Build the Docker Image

```bash
docker build -t bike-rental-prediction-api .
```

#### Step 6: Run the Docker Container

```bash
docker run -d -p 8000:80 --name bike-rental-prediction-api bike-rental-prediction-api
```

#### Step 7: Test the endpoints (again)

- API Root: http://127.0.0.1:8000/
- Swagger UI (API Documentation): http://127.0.0.1:8000/docs
- ReDoc (Alternative Documentation): http://127.0.0.1:8000/redoc

## Usage

| Endpoint | What you get |
| --- | --- |
| `GET /` | A greeting |
| `POST /predict` | The rentals of each hour, with the fields of the data set |
| `POST /v2/predict` | The rentals of each hour, with a date and real units |
| `POST /v2/explain` | The reasons of one prediction |
| `GET /health` | If the service is ready |
| `GET /model` | The data, the recipe and the errors of the model |

### Prediction Endpoint

Make a `POST` request to `/predict` with the following input format:

#### Request Body:

```json
[
  {
    "season": "Summer",
    "mnth": "June",
    "hr": 14,
    "holiday": "No",
    "weekday": "Monday",
    "workingday": "Yes",
    "weathersit": 1,
    "temp": 0.78,
    "atemp": 0.697,
    "hum": 0.43,
    "windspeed": 0.2537
  }
]
```
#### Response

```json
{
  "predictions": [254.43149180013674],
  "model_version": "2.0.0"
}
```

#### If the app is running, you can try this in a terminal:

```bash
curl -X POST "http://127.0.0.1:8000/predict"     -H "Content-Type: application/json"     -d '[
  {
    "season": "Summer",
    "mnth": "June",
    "hr": 14,
    "holiday": "No",
    "weekday": "Monday",
    "workingday": "Yes",
    "weathersit": 1,
    "temp": 0.78,
    "atemp": 0.697,
    "hum": 0.43,
    "windspeed": 0.2537
  },
  {
    "season": "Summer",
    "mnth": "June",
    "hr": 9,
    "holiday": "No",
    "weekday": "Tuesday",
    "workingday": "Yes",
    "weathersit": 2,
    "temp": 0.65,
    "atemp": 0.62,
    "hum": 0.55,
    "windspeed": 0.19
  },
  {
    "season": "Summer",
    "mnth": "June",
    "hr": 19,
    "holiday": "No",
    "weekday": "Wednesday",
    "workingday": "Yes",
    "weathersit": 1,
    "temp": 0.85,
    "atemp": 0.78,
    "hum": 0.4,
    "windspeed": 0.21
  }
]'
```

When a value is wrong, the answer has a status `422` and tells you where the mistake is.

### Date and real units

`/predict` needs a temperature between 0 and 1, and the season, the month and the weekday of the same day. `/v2/predict` works them out from the date, and receives what the thermometer says:

```bash
curl -X POST "http://127.0.0.1:8000/v2/predict" \
-H "Content-Type: application/json" \
-d '[
    {
        "starts_at": "2012-06-25T14:00:00",
        "weather": "clear",
        "temperature_c": 28.7,
        "humidity_percent": 43,
        "wind_kmh": 17
    }
]'
```

```json
{
  "predictions": [
    {
      "starts_at": "2012-06-25T14:00:00",
      "rentals": 254.4,
      "low": 174.5,
      "high": 347.9,
      "extrapolated": false
    }
  ],
  "model_version": "2.0.0"
}
```

The real rentals should be between `low` and `high` in 9 of each 10 hours. In the exam of the model it was 86.5%. The field `extrapolated` is `true` for a date outside of 2011 and 2012, the years that the model studied.

### Explanations

`/v2/explain` receives one hour with the same fields:

```bash
curl -X POST "http://127.0.0.1:8000/v2/explain" \
-H "Content-Type: application/json" \
-d '{
    "starts_at": "2012-06-25T14:00:00",
    "weather": "clear",
    "temperature_c": 28.7,
    "humidity_percent": 43,
    "wind_kmh": 17
}'
```

The answer has a summary for a person who doesn't work with models:

> We expect 254 bikes on Monday, June 25, 2012 at 14:00, and between 175 and 348 in 9 of each 10 hours like this one. The model expects 283 in the average hour of June 2012. From there, the day (Monday, working day) takes away 61, and the hour (14:00) adds 21.

It also has the bikes of each group of inputs, the prediction with other weather, the rentals of similar hours, and the limits of the explanation. The contributions describe the model, and they don't prove what causes the rentals.

<picture>
  <source media="(min-width: 600px) and (prefers-color-scheme: light)" srcset="docs/img/charts/explanation-light.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/charts/explanation-phone-light.svg">
  <source media="(min-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/charts/explanation-dark.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: dark)" srcset="docs/img/charts/explanation-phone-dark.svg">
  <img src="docs/img/charts/explanation-light.svg" alt="The way from the average hour to the prediction. The average hour of June 2012 has 283 bikes. From there, the day takes away 61, the hour adds 21, the weather adds 17 and the temperature takes away 6. The prediction is 254, and there were 251 real rentals.">
</picture>

## Training

The data is in the repo, so one command repeats the model of this API. The exam has the last five months of 2012, and the models only study the months before them:

| Model | Error (RMSE), in bikes |
| --- | ---: |
| The prototype of the notebook | 128.1 |
| A table with the mean of each hour | 112.8 |
| Version 2.0.0 | 61.8 |

An average hour of those months has 250 rentals. With the environment active, you can repeat the exam and train your own version:

```bash
python -m training.evaluate            # The same exam for the three of them
python -m training.train 2.1.0         # Trains a version, and leaves it in predictive_models/2.1.0
python -m training.promote 2.1.0       # Puts it in production, if it follows the rule
python -m training.promote --rollback  # Brings the previous version back
```

This `promote` says no, because the same recipe makes the same mistakes, and a new version needs 5% less error than the one in production. Change something in [`training/recipes.py`](training/recipes.py), train a 2.2.0 and ask again.

## Monitoring

Capital Bikeshare publishes [all its trips](https://capitalbikeshare.com/system-data), so we know what happened to a model that stopped studying in 2012:

<picture>
  <source media="(min-width: 600px) and (prefers-color-scheme: light)" srcset="docs/img/charts/months-light.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/charts/months-phone-light.svg">
  <source media="(min-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/charts/months-dark.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: dark)" srcset="docs/img/charts/months-phone-dark.svg">
  <img src="docs/img/charts/months-light.svg" alt="Mean rentals per hour of each month from January 2011 to November 2026, and what the model of 2012 expects from 2013. The prediction repeats 2012 every year, and the reality grows up to 975 rentals per hour in October 2024, with a fall in 2020. The alarm rings in February 2013.">
</picture>

The alarm rings in February 2013, two months after its last lesson. These commands repeat the test:

```bash
python -m monitoring.reality   # Downloads 2 GB, with the trips and the weather of the airport
python -m monitoring.report    # The two numbers of each month, and the alarm
python -m monitoring.policies  # Three answers to the alarm, with 167 trainings
```

## Tests

Your computer and GitHub Actions run the same checks:

```bash
pytest tests/     # Only the tests
scripts/check.sh  # The format, the linter, the types, the code of the article and the tests
scripts/smoke_test.sh bike-rental-prediction-api  # Starts the image and asks it for a prediction
```

## Notebook and article

They need libraries that the API doesn't use, so each one has its own group in `pyproject.toml`:

```bash
uv run --group notebook --with jupyterlab jupyter lab  # The notebook
uv run --group article quarto render communication     # The article, in docs/
uv run communication/diagrams/draw.py                  # The diagrams
```

The notebook saves its model over `predictive_models/catboost_model_19Dec2024.cbm`, and `git restore` brings back the one of the repo. The article needs [Quarto](https://quarto.org/docs/get-started/) (we use the version 1.11).

## Licenses

The code has the [MIT license](LICENSE). The text, the diagrams and the charts of the article have [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the hours of `data/`, which come from [Bike Sharing](https://doi.org/10.24432/C5W894) (Fanaee-T, 2013). The trips of Capital Bikeshare have [another one](https://capitalbikeshare.com/data-license-agreement) and stay in your computer, so this repo only has our metrics. The people of the diagrams are drawings of Irasutoya with [their own terms](communication/diagrams/irasutoya/README.md). This project has no relation with Capital Bikeshare.

## Citation

No need to cite, but it would mean a lot if you did! 😃 Feel free to use this code and project structure in your personal or work projects—make it yours!

## Contact

Let's keep in touch!

- LinkedIn: [José Pablo Barrantes](https://www.linkedin.com/in/jose-barrantes/)
- Bluesky: [doggofan77.bsky.social](https://bsky.app/profile/doggofan77.bsky.social)